from html import escape
from sklearn import metrics
from src.ui import st, num, pct, tr, note

def markup(rows):
    html = ['<div class="fl-results">']
    for row in rows:
        html.append(f'<div class="fl-row fl-{len(row)}">')
        for label, value, *tone in row:
            style=tone[0] if tone else "neutral"
            html.append(f'<div class="fl-card {style}"><span>{escape(label)}</span><strong>{escape(value)}</strong></div>')
        html.append('</div>')
    return ''.join(html)+'</div>'

def individual(score,threshold):
    review=score>=threshold
    decision=tr('İnceleme önerilir','Review recommended') if review else tr('Standart süreç','Standard processing')
    st.html(markup([[(tr('Başvuru','Applications'),'1'),
        (tr('Risk skoru','Risk score'),num(score*100,2)+' / 100','accent'),
        (tr('İnceleme eşiği','Review threshold'),num(threshold*100,4)+' / 100'),
        (tr('Öneri','Recommendation'),decision,'warn' if review else 'good')]]))
    note()

def results(df):
    n=len(df)
    flag=df.review_flag.astype(bool)
    k=int(flag.sum())
    scores=df.risk_score
    rows=[[(tr('Toplam başvuru','Applications'),num(n)),
           (tr('İncelemeye seçilen','Selected for review'),num(k),'accent'),
           (tr('Ortalama risk skoru','Mean risk score'),num(scores.mean(),4)),
           (tr('İnceleme eşiği','Review threshold'),num(scores[flag].min(),6) if k else '—')]]
    if 'fraud_bool' not in df:
        return rows
    y=df.fraud_bool.astype(int)
    total=int(y.sum())
    tp=int(y[flag].sum())
    fp=k-tp
    fn=total-tp
    rows.append([(tr('Dolandırıcılık vakası','Fraud cases'),num(total),'accent'),
                 ('Recall',pct(tp/total) if total else '—','good'),
                 ('Lift',num(tp*n/(k*total),2)+'×' if k and total else '—')])
    rows.append([(tr('Yakalanan vaka (TP)','True positives (TP)'),num(tp),'good'),
                 (tr('Yanlış alarm (FP)','False positives (FP)'),num(fp),'warn'),
                 (tr('Kaçırılan vaka (FN)','False negatives (FN)'),num(fn),'accent'),
                 (tr('Doğru negatif (TN)','True negatives (TN)'),num(n-k-fn))])
    if 0<total<n:
        rows[1].append(('ROC-AUC',num(metrics.roc_auc_score(y,scores),6)))
    return rows

def batch_summary(df):
    st.html(markup(results(df)))
    if 'fraud_bool' not in df:
        st.caption(tr('Performans ve tasarruf için fraud_bool sütunu gerekir.','Performance and savings require fraud_bool.'))
    elif df.fraud_bool.nunique()<2:
        st.caption(tr('Eğri metrikleri için her iki sınıf da gerekir.','Curve metrics require both classes.'))
    note()
