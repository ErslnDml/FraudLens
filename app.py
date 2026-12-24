import streamlit as st
st.set_page_config(page_title='FraudLens',page_icon=':material/shield:',layout='wide')
from src.ui import *
from src.analysis import single,batch


st.html((ROOT/'assets/styles.css').read_text(encoding='utf8').join(['<style>','</style>']))
if S.get('page') not in (1, 2):
    S.page = 1
for k in list(S):
    if k.startswith(('field_','sim_','filter_')):
        S[k]=S[k]
heading,language = st.columns([5,1],vertical_alignment='center')
with language:
    st.radio('TR / EN',['TR','EN'],horizontal=True,key='lang',label_visibility='collapsed')

with st.sidebar:
    st.html("""<div class="brand"><svg width="37" height="42" viewBox="0 0 40 44"><path d="M20 2L37 9V20Q37 34 20 42Q3 34 3 20V9Z" fill="#760823" stroke="#ff4763" stroke-width="2"/><path d="M9 23H15L19 14L23 28L27 20H32" fill="none" stroke="white" stroke-width="2.6"/></svg><span>Fraud<span style="color:#ff526d">Lens</span></span></div>""")

    st.divider()
    st.caption(tr('Karar politikası','Decision policy'))
    st.markdown('**Rank Averaging**  \nTop-K · '+pct(CAP/100,0))
    st.divider()
    st.caption(tr("Proje ekibi","Project team"))
    st.markdown("**DAMLA ERASLAN**  \n**BURAK GÖKÇE**")
with heading:
    st.html('<div class="eyebrow">FRAUDLENS &nbsp; / &nbsp; RISK INTELLIGENCE</div>')
    st.title(tr("Tekil Başvuru Analizi","Single Application Analysis") if S.page==1 else tr("Toplu Başvuru Analizi","Batch Analysis"))
def switch_page(i):
    S.page=i
for i, (col, label, icon) in enumerate(zip(st.columns(2), 
    [tr("Tekil Başvuru","Single Application"), tr("Toplu Başvuru","Batch Applications")],
    ["person_search","table_view"]),1):
    col.button(label,icon=f":material/{icon}:",width="stretch",type="primary" if S.page==i else "secondary",
               key=f"mode_{i}",on_click=switch_page,args=(i,))

panel=st.container()

labels=chosen=None
if S.page==1:
    single()
else:
    result=batch()
    if result is not None:

        if 'fraud_bool' in result and 'review_flag' in result:
            labels=result.fraud_bool
            chosen=result.review_flag
savings_html = ""
strip_style = ' style="grid-template-columns: repeat(2, minmax(0, 1fr))"'
if S.page == 2:
    strip_style = ""
    if labels is not None:
        hit=int(labels[chosen].sum())
        m={'Total Fraud':int(labels.sum()), 'Reviewed Applications':int(chosen.sum()),
           'False Alarms':int(chosen.sum())-hit, 'Missed Fraud':int(labels.sum())-hit, 'Detected Fraud':hit}
        saved=money(costs(m,**config('economic_assumptions')['base_scenario'])[2])
        context=tr('Yüklenen CSV simülasyonu','Uploaded CSV simulation')
    else:
        saved='—'
        context=tr('Etiketli CSV analizi gerekir','Requires a labelled CSV analysis')
    savings_html = f"""  <div><small>{tr('Beklenen net tasarruf','Expected net savings')}</small>
  <strong><b>{saved}</b></strong><small>{context}</small></div>"""
with panel:
    st.html(f"""
<div class="strip"{strip_style}>
  <div><small>{tr('MODEL','MODEL')}</small><strong>Rank Averaging</strong>CatBoost + XGBoost + LightGBM</div>
  <div><small>{tr('İnceleme kapasitesi','Review capacity')}</small><strong>Top-K · {pct(CAP/100,0)}</strong></div>
{savings_html}
</div>""")

