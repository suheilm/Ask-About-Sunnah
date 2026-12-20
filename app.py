from base64 import b64encode
from html import escape
from pathlib import Path

import pymupdf
import streamlit as st

from cloud import ask, ready
from context_manager import BudgetError
from ingest import DATA, DB, RAW
from search import local

UI = Path(__file__).resolve().parent / 'ui'
NAMES = {'': 'Both collections', 'bukhari': 'Sahih al-Bukhari', 'muslim': 'Sahih Muslim'}
EXAMPLES = [
    ('favorite', 'What role do intentions play in deeds?'),
    ('diversity_1', 'How should we treat our parents?'),
    ('dark_mode', 'What if I eat forgetfully while fasting?'),
]
st.set_page_config(page_title='Ask About Sunnah', page_icon='📖', layout='centered')
st.html('<style>' + (UI / 'style.css').read_text() + '</style>')
state = st.session_state
online = ready() and (DATA/'published.json').exists()
has_request = bool(state.get('request'))


def choose(question):
    state.q = question
    state.request = question
    state.scope = state.get('collection', '')


def submit():
    choose(state.q.strip())


def reset():
    for k in ('request', 'last', 'q', 'stats', 'result', 'scope'):
        state.pop(k, None)


def show_reference(r):
    start, end = r['page_start'], r['page_end']
    pages = f'Page {start}' if start == end else f'Pages {start}–{end}'
    st.html(f"""<div class="eyebrow reference-label">Hadith reference</div><div class="citation"><strong>{NAMES[r['collection']]}</strong>
    <span>{escape(r['reference'])}</span></div>""")
    st.caption(f"{r['translator']} · English translation · {pages}")
    with st.expander('Original PDF', icon=':material/picture_as_pdf:'):
        path = RAW/r['file']
        if not path.exists():
            st.info('The original PDF is unavailable. Run the source download step in the README.')
            return
        with pymupdf.open(path) as pdf:
            for n in range(start-1, end):
                st.image(pdf[n].get_pixmap(matrix=pymupdf.Matrix(1.4, 1.4)).tobytes('png'),
                         caption=f'Page {n+1}', width='stretch')


with st.container(key='nav'):
    brand, about = st.columns([4, 1], vertical_alignment='center')
    with brand:
        mark = b64encode((UI/"mark.svg").read_bytes()).decode()
        st.html(f"""<div class="brand"><img src="data:image/svg+xml;base64,{mark}" alt="" width="36" height="36">Ask About Sunnah</div>""")
    with about:
        with st.popover('About', icon=':material/info:', type='tertiary'):
            st.markdown('**About this library**')
            st.write('Search the English translations of Sahih al-Bukhari by M. Muhsin Khan and Sahih Muslim by Abdul Hamid Siddiqui. References follow these PDF editions.')
            st.write('AI selects a passage and suggests a summary. Read the full narration for context. This learning tool does not provide personal religious rulings.')
            if online:
                st.caption('OpenAI receives your question and relevant passages. Pinecone receives the search vector. Avoid sharing personal details.')
            else:
                st.caption('Local search only. To enable AI, configure the two keys, upload the index and restart Streamlit as described in the README.')

if not DB.exists():
    st.info('Prepare the library with uv run python fetch_sources.py and uv run python ingest.py.')
    st.stop()

if not has_request:
    art = b64encode((UI/'skyline.svg').read_bytes()).decode()
    st.html(f"""<div class="hero"><img src="data:image/svg+xml;base64,{art}" alt="">
    <h1>Explore the <em>Sunnah</em></h1>
    <p>Ask a question and read the Hadith behind the answer.</p></div>""")
else:
    st.button('New question', icon=':material/arrow_back:', type='tertiary', on_click=reset)

if not online:
    st.caption('Local search only · Use keywords to find narrations. See About for AI setup.')

with st.form('ask', border=False, enter_to_submit=True):
    st.text_area('Your question', key='q', height='content', label_visibility='collapsed',
                  placeholder='What would you like to know?' if online else 'Search for a word or phrase',
                  max_chars=None if online else 500)
    scope, send = st.columns([3, 1], vertical_alignment='center')
    with scope:
        st.selectbox('Search in', list(NAMES), format_func=NAMES.get, key='collection',
                     label_visibility='collapsed')
    with send:
        st.form_submit_button('Ask' if online else 'Search', icon=':material/arrow_forward:',
                              icon_position='right', type='primary', width='stretch', on_click=submit)

if not has_request:
    st.html('<div class="ideas">Try a question</div>')
    with st.container(key='samples'):
        for col, (icon, question), keywords in zip(st.columns(3), EXAMPLES, ("Intentions and deeds","Kindness to parents","Eating forgetfully fasting")):
            with col:
                st.button(question if online else keywords, wrap=True, icon=f':material/{icon}:', on_click=choose,
                          args=(question if online else keywords,), width='stretch')
    st.html('<div class="foot">Sahih al-Bukhari <b>✦</b> Sahih Muslim</div>')
    st.stop()

q, collection = state.request, state.scope
if not online:
    results = local(q, collection, 5)
    if not results:
        st.info('No passages matched all search terms. Try fewer words or another spelling.')
    for record in results:
        with st.container(border=True):
            st.text(record['text'])
            show_reference(record)
    st.stop()

key = ('segments-v2', q, collection)
if state.get('last') != key:
    try:
        with st.spinner('Looking for a supporting narration…'):
            state.stats = {}
            state.result = ask(q, collection, stats=state.stats)
        state.last = key
    except BudgetError as exc:
        st.warning(str(exc))
        st.stop()
    except Exception:
        st.error('We couldn’t check the sources. Try again or check the connection and API settings.')
        st.stop()

if state.result:
    answer, record = state.result
    with st.container(key='answer'):
        st.html('<div class="eyebrow">Full narration</div>')
        st.text(record['text'])
        with st.expander('AI summary', expanded=True, icon=':material/auto_awesome:'):
            st.text(answer.summary)
            st.caption('This summary focuses on your question. Read the full narration above for context.')
        show_reference(record)
else:
    st.info(state.stats.get('Message', 'I couldn’t verify a direct answer in the selected sources. Try a more specific question.'))
if state.stats:
    with st.expander('Retrieval and token usage', icon=':material/analytics:'):
        st.json(state.stats)
