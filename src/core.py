from pathlib import Path
import json
import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT/'data/samples'
MET = ROOT/'reports/metrics'
PRED = ROOT/'reports/predictions'

def config(name):
    return json.loads((ROOT/'config'/f'{name}.json').read_text(encoding='utf-8-sig'))

SC = config('input_schema')
FIELDS = SC['input_features']
DETAIL = SC['feature_details']
CAP = config('decision_policy')['review_capacity_percent']
NAMES = ['CatBoost','XGBoost','LightGBM']

def prepare(df):
    diff = set(df.columns).difference(['fraud_bool']) ^ set(FIELDS)
    if diff or df.empty or df.columns.has_duplicates:
        raise ValueError(', '.join(sorted(diff)) or 'CSV')
    x = df[FIELDS].copy()
    for col in FIELDS + (['fraud_bool'] if 'fraud_bool' in df else []):
        d = DETAIL.get(col, {'allowed_values':[0,1]})
        if 'categories' in d:
            if not df[col].isin(d['categories']).all():
                raise ValueError(col)
            continue
        v = pd.to_numeric(df[col],errors='coerce')
        if (v.isna() & df[col].notna()).any() or np.isinf(v).any():
            raise ValueError(col)
        if d.get('allow_missing'):
            v = v.mask(v.lt(0) if col=='intended_balcon_amount' else v.eq(-1))
            x[col+'_missing'] = v.isna().astype(int)
        elif v.isna().any():
            raise ValueError(col)
        if 'allowed_values' in d and not v.isin(d['allowed_values']).all():
            raise ValueError(col)
        if d.get('dtype')=='int64' and (v.dropna()%1!=0).any():
            raise ValueError(col)
        if col in FIELDS:
            x[col] = v
    return x[SC['model_features']]

def cat_features(x, cats, order):
    z = x.copy()
    z['housing_status'] = z.housing_status.replace(dict.fromkeys(['BD','BF','BG'],'Other'))
    z['device_os'] = z.device_os.replace(dict.fromkeys(['linux','other'],'linux_other'))
    z['high_income_high_limit'] = ((z.income.round(1)==.9)&(z.proposed_credit_limit>=1900)).astype(int)
    z['phone_combination'] = z.phone_home_valid.astype(int).astype(str)+'_'+z.phone_mobile_valid.astype(int).astype(str)
    z[cats] = z[cats].astype(str)
    return z[order]

def ensemble(raw, refs):
    ranks = {}
    for key, ref in refs.items():
        s = np.asarray(raw[key],float)
        if not np.isfinite(s).all() or not len(ref):
            raise ValueError(key)
        l,r = [np.searchsorted(ref,s,side) for side in ('left','right')]
        ranks[key] = np.clip(np.where(r>l,(l+r+1)/(2*len(ref)),l/len(ref)),0,1)
    ranks = pd.DataFrame(ranks)
    return ranks, ranks.mean(axis=1).to_numpy()

def selection(scores):
    order = np.argsort(-np.asarray(scores),kind='stable')
    rank = np.empty_like(order)
    rank[order] = np.arange(1,len(order)+1)
    return rank,rank<=round(len(order)*CAP/100)

def threshold():
    s = np.load(PRED/'validation_ensemble_scores.npy')
    return s[selection(s)[1]].min()

class Engine:
    def __init__(self):
        folder = ROOT/'models'
        self.models = {k:joblib.load(folder/v) for k,v in config('ensemble_config')['models'].items()}
        self.refs = joblib.load(folder/'reference_distributions.pkl')
        self.cats = joblib.load(ROOT/'config/cb_combined_categories.pkl')

    def predict(self,df):
        from catboost import Pool
        x = prepare(df)
        raw = {}
        for key, model in self.models.items():
            data = Pool(cat_features(x,self.cats,model.feature_names_),cat_features=self.cats) if key.startswith('CatBoost') else x
            raw[key] = model.predict_proba(data)[:,1]
        ranks,scores = ensemble(raw,self.refs)
        out = pd.DataFrame({'application_id':np.arange(len(df))+1,'risk_score':scores})
        out['risk_rank'],out['review_flag'] = selection(scores)
        for key in raw:
            name = key.split()[0].lower()
            out[name+'_score'] = raw[key]
            out[name+'_rank'] = ranks[key]
        return out

def costs(m,fraud_loss,review_cost,false_positive_cost,prevention_rate):
    baseline = m['Total Fraud']*fraud_loss
    parts = [m['Reviewed Applications']*review_cost,m['False Alarms']*false_positive_cost,
             (m['Missed Fraud']+m['Detected Fraud']*(1-prevention_rate))*fraud_loss]
    return baseline,parts,baseline-sum(parts)

