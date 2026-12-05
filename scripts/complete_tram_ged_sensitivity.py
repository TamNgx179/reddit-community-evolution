#!/usr/bin/env python3
"""Complete GED threshold sensitivity using frozen predictions and locked bootstrap."""
from __future__ import annotations
import argparse, csv, importlib.util, json, math
from collections import defaultdict
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
BASE_SCRIPT = HERE / 'analyze_tram_ged_threshold_sensitivity.py'
COHORTS = ('college-admissions-001', 'hockey-community-001')
CLASSES = ('stable', 'grow', 'shrink', 'merge', 'split', 'dissolve')
KEY4 = ('reference_id', 'feature_month', 'community_id', 'label_month')
KEY5 = (*KEY4, 'label_reference_id')
REQUIRED = (*KEY5, 'cohort', 'model', 'seed', 'y_true', 'y_pred')
DEFAULT_OUT = REPO / 'analysis_outputs_20261205_ged_sensitivity_extended'


def load_base():
    spec = importlib.util.spec_from_file_location('ged_sensitivity_base', BASE_SCRIPT)
    if spec is None or spec.loader is None: raise RuntimeError(f'Cannot load {BASE_SCRIPT}')
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod


def read_csv(path):
    with Path(path).open(encoding='utf-8-sig', newline='') as f: return list(csv.DictReader(f))


def write_csv(path, rows):
    if not rows: raise ValueError(f'Refusing to write empty table: {path.name}')
    with path.open('x', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


def k(row, fields): return tuple(str(row[x]) for x in fields)


def next_month(s):
    y, m = map(int, s.split('-')); m += 1
    if m == 13: y, m = y + 1, 1
    return f'{y:04d}-{m:02d}'


def calendar_months(values):
    y, m = map(int, min(values).split('-')); ey, em = map(int, max(values).split('-'))
    out = []
    while (y, m) <= (ey, em):
        out.append(f'{y:04d}-{m:02d}'); m += 1
        if m == 13: y, m = y + 1, 1
    return out


def validate_predictions(rows, cohort):
    if not rows: raise ValueError(f'No predictions for {cohort}')
    missing = sorted(set(REQUIRED) - set(rows[0]))
    if missing: raise ValueError(f'{cohort}: missing columns {missing}')
    groups, models, truth_by_key, seen = defaultdict(list), defaultdict(set), {}, set()
    for r in rows:
        if any(not str(r.get(c, '')).strip() for c in REQUIRED): raise ValueError(f'{cohort}: blank required field')
        if r['cohort'] != cohort: raise ValueError('Cohort partition mismatch')
        if r['y_true'] not in CLASSES or r['y_pred'] not in CLASSES: raise ValueError('Invalid event class')
        for col in ('feature_month', 'label_month'):
            try:
                yy, mm = map(int, r[col].split('-'))
                if len(r[col]) != 7 or not 1 <= mm <= 12: raise ValueError
            except Exception as e: raise ValueError(f'Invalid YYYY-MM: {col}={r[col]}') from e
        if r['label_month'] != next_month(r['feature_month']): raise ValueError('label_month must follow feature_month')
        r['seed'] = int(r['seed']); ident = (*k(r, KEY5), r['model'], r['seed'])
        if ident in seen: raise ValueError(f'Duplicate prediction: {ident}')
        seen.add(ident); groups[(r['model'], r['seed'])].append(r); models[r['model']].add(r['seed'])
        sk = k(r, KEY5)
        if sk in truth_by_key and truth_by_key[sk] != r['y_true']: raise ValueError('Inconsistent y_true across models/seeds')
        truth_by_key[sk] = r['y_true']
    seedsets = list(models.values())
    if any(x != seedsets[0] for x in seedsets[1:]): raise ValueError('Models have different seed sets')
    expected = set(truth_by_key)
    for (model, seed), group in groups.items():
        if {k(r, KEY5) for r in group} != expected: raise ValueError(f'Incomplete prediction keys: {model}/{seed}')
    return {'models': sorted(models), 'seeds': sorted(seedsets[0]), 'prediction_rows': len(rows),
            'unique_sample_keys': len(expected), 'model_seed_groups': len(groups),
            'label_months_observed': sorted({r['label_month'] for r in rows})}


def matrix_for(rows, truth_field):
    ix = {v:i for i,v in enumerate(CLASSES)}; cm = np.zeros((6,6), dtype=np.int64)
    for r in rows: cm[ix[r[truth_field]], ix[r['y_pred']]] += 1
    return cm


def metrics(cm):
    support = cm.sum(axis=1); predicted = cm.sum(axis=0); tp = np.diag(cm)
    p = np.divide(tp, predicted, out=np.zeros(6), where=predicted != 0)
    r = np.divide(tp, support, out=np.zeros(6), where=support != 0)
    f = np.divide(2*p*r, p+r, out=np.zeros(6), where=(p+r) != 0)
    return float(f.mean()), p, r, f, support


def run_cohort(cohort, preds, labels_by_config, configs, draws, block, seed):
    v = validate_predictions(preds, cohort); models, seeds = v['models'], v['seeds']
    baseline = {k(x, KEY4): x for x in labels_by_config['baseline']}
    if len(baseline) != len(labels_by_config['baseline']): raise ValueError('Duplicate baseline GED key')
    for p in preds:
        key = k(p, KEY4)
        if key not in baseline or p['y_true'] != baseline[key]['label'] or baseline[key]['status'] != 'eligible':
            raise ValueError(f'{cohort}: prediction does not match eligible baseline GED case: {key}')
    current_maps = {}
    for name, *_ in configs:
        rows = labels_by_config[name]; mp = {k(x, KEY4): x for x in rows}
        if len(mp) != len(rows) or set(mp) != set(baseline): raise ValueError(f'{cohort}/{name}: GED case universe mismatch')
        current_maps[name] = mp
    months = calendar_months(v['label_months_observed'])
    if len(months) < block: raise ValueError(f'{cohort}: insufficient calendar months')
    month_idx = {m:i for i,m in enumerate(months)}
    # One RNG schedule per cohort, shared across all configs/models/seeds/views.
    rng = np.random.default_rng(seed); nblocks = math.ceil(len(months)/block); draws_idx=[]
    for _ in range(draws):
        starts = rng.integers(0, len(months)-block+1, size=nblocks)
        picked = [months[s+j] for s in starts for j in range(block)][:len(months)]
        draws_idx.append(np.asarray([month_idx[m] for m in picked], dtype=np.int64))
    overall_out, monthly_out, boot_out = [], [], []
    for config, *_ in configs:
        current = current_maps[config]
        # Confusion matrix cube: model, seed, view, month, true, predicted.
        cubes = {}
        for model in models:
            for sd in seeds:
                for view in ('original', 'common_original', 'alternative'):
                    cubes[(model,sd,view)] = np.zeros((len(months),6,6), dtype=np.int64)
        ix = {x:i for i,x in enumerate(CLASSES)}
        for p in preds:
            ged = current[k(p, KEY4)]; mi = month_idx[p['label_month']]
            for view in ('original','common_original','alternative'):
                if view != 'original' and ged['status'] != 'eligible': continue
                truth = p['y_true'] if view != 'alternative' else ged['label']
                cubes[(p['model'],p['seed'],view)][mi,ix[truth],ix[p['y_pred']]] += 1
        observed, boot_scores = {}, {}
        for model in models:
            for view in ('original','common_original','alternative'):
                seed_cubes = [cubes[(model,sd,view)] for sd in seeds]
                per_seed = [metrics(c.sum(axis=0))[0] for c in seed_cubes]
                observed[(model,view)] = float(np.mean(per_seed))
                boot_vals = np.zeros(draws)
                for di, chosen in enumerate(draws_idx):
                    boot_vals[di] = np.mean([metrics(c[chosen].sum(axis=0))[0] for c in seed_cubes])
                boot_scores[(model,view)] = boot_vals
                for sd in seeds:
                    cube = cubes[(model,sd,view)]; full = cube.sum(axis=0)
                    macro,p,r,f,support = metrics(full)
                    overall_out.append({'cohort':cohort,'config':config,'model':model,'seed':sd,
                        'scoring_view':view,'row_type':'macro','n':int(full.sum()),'macro_f1_six':macro,
                        'label':'','precision':'','recall':'','f1':'','support':''})
                    for j,label in enumerate(CLASSES):
                        overall_out.append({'cohort':cohort,'config':config,'model':model,'seed':sd,
                            'scoring_view':view,'row_type':'class','n':'','macro_f1_six':macro,
                            'label':label,'precision':float(p[j]),'recall':float(r[j]),
                            'f1':float(f[j]),'support':int(support[j])})
                    for mi,month in enumerate(months):
                        cm=cube[mi]; mm,mp,mr,mf,ms=metrics(cm)
                        monthly_out.append({'cohort':cohort,'config':config,'model':model,'seed':sd,
                            'scoring_view':view,'row_type':'macro','label_month':month,'n':int(cm.sum()),
                            'macro_f1_six':mm,'label':'','precision':'','recall':'','f1':'','support':''})
                        for j,label in enumerate(CLASSES):
                            monthly_out.append({'cohort':cohort,'config':config,'model':model,'seed':sd,
                                'scoring_view':view,'row_type':'class','label_month':month,'n':'',
                                'macro_f1_six':mm,'label':label,'precision':float(mp[j]),
                                'recall':float(mr[j]),'f1':float(mf[j]),'support':int(ms[j])})
        for model in models:
            for contrast,left,right in (('selection_effect','common_original','original'),
                                        ('label_effect','alternative','common_original'),
                                        ('total_effect','alternative','original')):
                delta = observed[(model,left)] - observed[(model,right)]
                boot_delta = boot_scores[(model,left)] - boot_scores[(model,right)]
                boot_out.append({'cohort':cohort,'config':config,'model':model,'contrast':contrast,
                    'delta_left_minus_right':delta,'ci_low':float(np.quantile(boot_delta,.025)),
                    'ci_high':float(np.quantile(boot_delta,.975)),'draws':draws,
                    'block_length_months':block,'bootstrap_seed':seed,'n_calendar_months':len(months),
                    'n_prediction_cases':v['unique_sample_keys'],'status':'percentile_paired_block_bootstrap'})
    summary = {**v,'cohort':cohort,'calendar_months':months,'n_calendar_months':len(months),
        'bootstrap_draws':draws,'block_length_months':block,'bootstrap_seed':seed,'status':'PASS'}
    return overall_out, monthly_out, boot_out, summary


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--ged-dir',type=Path,default=Path.home()/'Downloads'/'ged-threshold-inputs-hockey-college-20261205-extracted')
    ap.add_argument('--predictions',type=Path,default=REPO/'reports/tables/history_rule_baselines_20261130/predictions_cohort_baselines.csv')
    ap.add_argument('--output',type=Path,default=DEFAULT_OUT)
    ap.add_argument('--draws',type=int,default=2000); ap.add_argument('--block-length',type=int,default=3); ap.add_argument('--seed',type=int,default=2026)
    a=ap.parse_args()
    if a.draws<1 or a.block_length<1: raise ValueError('draws and block length must be positive')
    ged=a.ged_dir.expanduser().resolve(); predpath=a.predictions.expanduser().resolve(); out=a.output.expanduser().resolve()
    if not ged.is_dir(): raise FileNotFoundError(ged)
    if not predpath.is_file(): raise FileNotFoundError(predpath)
    if out.exists(): raise FileExistsError(f'Output exists; choose another path: {out}')
    base=load_base(); predrows=read_csv(predpath); bycohort=defaultdict(list)
    for r in predrows: bycohort[r['cohort']].append(r)
    labels={}; audit=[]
    for cohort in COHORTS:
        for name,alpha,beta,dissolve in base.CONFIGS:
            reduced,check=base.reduce_cohort(cohort,ged,alpha,beta,dissolve); labels[(cohort,name)]=reduced
            if name=='baseline':
                bad=check['baseline_mismatches']
                if bad or check['baseline_accepted_pairs']!=check['recomputed_accepted_pairs']:
                    raise ValueError(f'{cohort}: baseline reproduction failed: {len(bad)} label mismatches')
                audit.append({'cohort':cohort,'label_rows':check['label_rows'],'pair_rows':check['pair_rows'],
                    'baseline_accepted_pairs':check['baseline_accepted_pairs'],'recomputed_accepted_pairs':check['recomputed_accepted_pairs'],
                    'mismatch_count':len(bad),'status':'PASS'})
    all_o=[]; all_m=[]; all_b=[]; summaries=[]
    for cohort in COHORTS:
        co={name:labels[(cohort,name)] for name,*_ in base.CONFIGS}
        o,m,b,s=run_cohort(cohort,bycohort[cohort],co,base.CONFIGS,a.draws,a.block_length,a.seed)
        all_o+=o; all_m+=m; all_b+=b; summaries.append(s)
    out.mkdir(parents=True,exist_ok=False)
    write_csv(out/'per_class_sensitivity.csv',all_o)
    write_csv(out/'monthly_class_sensitivity.csv',all_m)
    write_csv(out/'paired_bootstrap_sensitivity.csv',all_b)
    summary={'status':'complete','scope':'GED sensitivity on frozen predictions and aggregate GED handoff evidence; no refits',
        'predictions':str(predpath),'ged_input':str(ged),'output_directory':str(out),'baseline_reproduction':audit,
        'bootstrap':{'draws':a.draws,'block_length_months':a.block_length,'seed':a.seed,
            'confidence_interval':'95% percentile','calendar_axis':'continuous YYYY-MM; absent months have zero confusion matrices',
            'paired_sampling':'same block draws across configs/models/seeds/views within cohort',
            'aggregation':'six-class Macro-F1 per seed, then mean across seeds'},
        'cohorts':summaries,'output_rows':{'per_class_sensitivity':len(all_o),'monthly_class_sensitivity':len(all_m),'paired_bootstrap_sensitivity':len(all_b)},
        'interpretation':['Selection effect: common-original minus original.','Label effect: alternative minus common-original.',
            'Total effect: alternative minus original.','F1 changes do not establish model improvement because GED labels and/or scored cases change.',
            'Newly eligible cases without frozen predictions are not scored.']}
    with (out/'sensitivity_summary.json').open('x',encoding='utf-8',newline='\n') as f: json.dump(summary,f,ensure_ascii=False,indent=2,allow_nan=False); f.write('\n')
    print(json.dumps({'status':'complete','output_directory':str(out),'baseline_reproduction':audit,
        'cohorts':[{'cohort':x['cohort'],'prediction_rows':x['prediction_rows'],'sample_keys':x['unique_sample_keys'],
            'calendar_months':x['n_calendar_months'],'model_seed_groups':x['model_seed_groups']} for x in summaries],
        'output_rows':summary['output_rows']},ensure_ascii=False,indent=2))

if __name__=='__main__': main()

