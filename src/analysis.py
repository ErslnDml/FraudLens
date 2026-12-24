import csv
import io

from src.ui import *

from fraud_panel import individual, batch_summary

import json
from pathlib import Path

limits_file=Path(__file__).with_name('fraudlens_ranges.json')
limits=json.loads(limits_file.read_text(encoding="utf8")) if limits_file.exists() else {}

SECTIONS=[
 ('person','Müşteri Bilgileri','Profile',[(0,4),(14,17),(15,)]),
 ('location_on','Kimlik ve İkamet Bilgileri','Identity and address',[(1,8),(2,3),(13,)]),
 ('database','Finansal Bilgiler','Finances',[(6,7),(20,21),(22,12)]),
 ('call','İletişim Bilgileri','Contact',[(16,18,19)]),
 ('bar_chart','Başvuru Davranışları','Behaviour',[(5,23),(9,10),(11,)]),
 ('laptop','Cihaz ve Oturum Bilgileri','Device',[(24,25),(26,27),(28,)])]

def control(f,label):
    d=DETAIL[f]
    key='field_'+f
    unknown=tr('Bilinmiyor','Unknown')
    if d['type']=='binary':
        return st.segmented_control(label,[1,0],key=key,width='stretch',
            format_func=lambda x:tr('Evet','Yes') if x else tr('Hayır','No'))
    if 'categories' in d or f=='proposed_credit_limit':
        opts=d['categories'] if 'categories' in d else list(map(int,d['observed_values']))
        return st.selectbox(label,opts,index=None,key=key,placeholder=tr('Seçiniz','Select an option'),filter_mode=None)
    if f in ('income','customer_age','device_distinct_emails_8w'):
        opts=list(range(len(d['observed_values'])))
        if d['allow_missing']:opts.append(-1)
        def render(i):
            if i==-1:return unknown
            return num(d['observed_values'][i],1 if f=='income' else 0)
        i=st.segmented_control(label,opts,format_func=render,key=key,width='stretch')
        return None if i in (None,-1) else d['observed_values'][i]
    lo,hi=limits.get(f,(d['observed_min'],d['observed_max']))
    optional=d.get('allow_missing')
    disabled=optional and S.get(key+'_unknown',True)
    integer=d['dtype']=='int64' or f.endswith('months_count')
    if integer:
        lo,hi=int(lo),int(hi)
        step,fmt=1,'%d'
    else:
        lo,hi=float(lo),float(hi)
        step,fmt=(0.001,'%.3f') if f=='name_email_similarity' else (0.01,'%.2f')
    default=max(lo,min(hi,d['default']))
    default=int(default) if integer else float(round(default,3 if step==0.001 else 2))
    default=max(lo,min(default,hi))
    if lo==hi:
        v=st.selectbox(label,[lo],key=key,disabled=disabled)
    else:
        v=st.slider(label,lo,hi,default,step=step,format=fmt,key=key,disabled=disabled)
    if optional and st.checkbox(unknown,value=True,key=key+'_unknown'):
        return None
    return v

def single():
    labels=names()
    values={}
    st.caption(tr('Kaydırıcıların başlangıç değerlerini kontrol edin. İsteğe bağlı bir değer seçmek için “Bilinmiyor” işaretini kaldırın.',
                  'Check the initial slider values. Uncheck “Unknown” to select an optional value.'))
    with st.container(key='fl_single'):
        for icon,title,en,rows in SECTIONS:
            with st.container(key='group_'+icon,gap=None):
                st.markdown(f'### :material/{icon}: {tr(title,en)}')
                for row in rows:
                    columns=st.columns(len(row)) if len(row)>1 else [st.container()]
                    for col,i in zip(columns,row):
                        with col:
                            f=FIELDS[i]
                            values[f]=control(f,labels[f])
    if st.button(tr('Riski analiz et','Assess risk'),type='primary',width='stretch',key='fl_submit'):
        missing=[labels[k] for k,v in values.items() if (v is None or v=='') and not DETAIL[k].get('allow_missing')]
        if missing:
            st.error(tr('Zorunlu alanları doldurun. ','Complete the required fields. ')+', '.join(missing))
            return
        df = pd.DataFrame([{k:np.nan if v is None or v=='' else str(v).replace(',','.') for k,v in values.items()}])
        try:
            prepare(df)
            S.individual = values,engine().predict(df).iloc[0]
        except ValueError as e:
            st.error(tr('Geçersiz alan — ','Invalid field — ')+labels.get(str(e),str(e)))
    if 'individual' in S and values==S.individual[0]:
        r = S.individual[1]
        individual(r.risk_score,cutoff())
        with st.expander(tr('Model katkıları','Model contributions')):
            ranks = [r[n.lower()+'_rank'] for n in NAMES]
            st.table(pd.DataFrame({'Model':NAMES,tr('Ham skor','Raw score'):[num(r[n.lower()+'_score'],6) for n in NAMES],
                'Rank':[num(v,6) for v in ranks],tr('Katkı (⅓)','Contribution (⅓)'):[num(v/3,6) for v in ranks]}).set_index('Model'))

def read_csv(data):
    text = data.decode('utf-8-sig')
    sep = ';' if ';' in text.splitlines()[0] else ','
    rows = csv.reader(io.StringIO(text),delimiter=sep,strict=True)
    header = next(rows)
    if len(set(header))!=len(header) or any(len(row)!=len(header) for row in rows if row):
        raise ValueError('CSV')
    return pd.read_csv(io.StringIO(text),sep=sep,decimal=',' if sep==';' else '.',keep_default_na=False,na_values=[''])

def batch():
    st.info(tr('Sabit referanslarla skorlanır. Bu dosyadaki en yüksek %15 incelemeye seçilir. Eşitlikte dosya sırası korunur.',
               'Scores use fixed references. Review covers the top 15% of this file, preserving input order for ties.'))
    a,b = st.columns([3,2])
    b.download_button(tr('CSV şablonu','CSV template'),pd.DataFrame(columns=FIELDS).to_csv(index=False).encode('utf-8-sig'),'input_template.csv',icon=':material/download:')
    a.caption(tr('29 giriş sütunu zorunludur. Performans ve tasarruf için fraud_bool (0 veya 1) ekleyin.',
                 'Include all 29 input columns. Add fraud_bool (0 or 1) for performance and savings.'))
    f=st.file_uploader(tr('CSV yükle','Upload CSV'),type=['csv'],key='applications_csv')
    if f is None:
        S.pop('result',None)
        return
    data=f.getvalue()
    if 'result' in S and S.result[0]!=data:
        S.pop('result')
    try:
        df = read_csv(data)
        prepare(df)
        if "fraud_bool" in df:
            df["fraud_bool"]=pd.to_numeric(df.fraud_bool).astype(int)
    except (ValueError,csv.Error,StopIteration,IndexError) as e:
        st.error(tr('CSV şemasını, kodlamayı ve değerleri kontrol edin. ','Check CSV schema, encoding and values. ')+(str(e) if type(e)==ValueError else ''))
        return
    if 'result' not in S:
        st.caption(num(len(df))+' · '+tr('Şema doğrulandı','Schema validated'))
    if st.button(tr('Toplu analiz başlat','Run batch analysis'),type='primary'):
        out = pd.concat([engine().predict(df),df],axis=1)
        S.result = data,out.sort_values('risk_rank')
    if 'result' not in S or S.result[0]!=data:
        st.dataframe(df.head(5).rename(columns=names()),hide_index=True)
        return df
    out = S.result[1]
    selected = out[out.review_flag]
    batch_summary(out)
    options = tr('Tümü|İnceleme|Standart süreç','All|Selected|Standard processing').split('|')
    masks = [out.review_flag.notna(),out.review_flag,~out.review_flag]
    if 'fraud_bool' in out:
        options += ['FP','FN']
        masks += [out.review_flag & out.fraud_bool.eq(0),~out.review_flag & out.fraud_bool.eq(1)]
    a,b = st.columns(2)
    idx = a.selectbox(tr('Karar','Decision'),range(len(options)),format_func=options.__getitem__,key=persistent('filter_decision'+str(len(options)),0))
    lo,hi = b.slider(tr('Skor aralığı','Score range'),0.,1.,key=persistent('filter_range',(0.,1.)))
    view = out[masks[idx]&out.risk_score.between(lo,hi)]
    labels = dict(names(),application_id=tr('Satır','Row'),risk_rank=tr('Sıra','Rank'),risk_score=tr('Risk skoru','Risk score'),review_flag=tr('İnceleme','Review'),fraud_bool=tr('Gerçek etiket','Actual label'))
    for n in NAMES:
        labels[n.lower()+'_score']=n+tr(' skoru',' score')
        labels[n.lower()+'_rank']=n+' rank'
    st.dataframe(view.rename(columns=labels),hide_index=True)
    for col,label,frame,fn in zip(st.columns(3),tr('Tümü|İnceleme listesi|Filtrelenmiş','All|Review list|Filtered').split('|'),[out,selected,view],['all','review','filtered']):
        col.download_button(label+' · CSV',frame.to_csv(index=False).encode('utf-8-sig'),fn+'.csv',icon=':material/download:')




    return out
