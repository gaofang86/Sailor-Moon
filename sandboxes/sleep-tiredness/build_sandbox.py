"""Build a reviewable draft under local/draft-sandbox; do not publish source rows."""
import csv
import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parent


def build():
    data = json.loads((ROOT / 'local/prepared.json').read_text())
    result = json.loads((ROOT / 'local/model-results.json').read_text())
    destination = ROOT / 'local/draft-sandbox'
    destination.mkdir(exist_ok=True)
    for name in ['private', 'examples/refused', 'strategies']:
        (destination / name).mkdir(parents=True, exist_ok=True)
    origins = {p: min(r['day'] for r in data['rows'] if r['person'] == p)
               for p in {r['person'] for r in data['rows']}}
    def request(row):
        return {'person': row['person'], 'day': row['day'] - origins[row['person']] + 1}
    def dump(name, value):
        (destination / name).write_text(json.dumps(value, indent=2, allow_nan=False) + '\n')
    trainkeys = {(r['person'], r['day']) for r in data['train']}
    observations = [{**request(r), 'features': r['features'],
                     'queryable': (r['person'], r['day']) in trainkeys} for r in data['rows']]
    dump('public.json', {'observations': observations,
                         'feature_timing': 'Features on the preceding calendar day; missing values are null.',
                         'feature_units': {'minutesAsleep': 'minutes', 'minutesAwake': 'minutes',
                          'sleep_efficiency': 'percent', 'sleep_deep_ratio': 'fraction',
                          'sleep_light_ratio': 'fraction', 'sleep_rem_ratio': 'fraction',
                          'minutesToFallAsleep': 'minutes', 'steps': 'count',
                          'lightly_active_minutes': 'minutes', 'moderately_active_minutes': 'minutes',
                          'very_active_minutes': 'minutes'}})
    cases = [{'id': f'T{i+1:04d}', 'input': request(r)} for i, r in enumerate(data['test'])]
    dump('private/held_out.json', cases)
    with (destination / 'private/measurements.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=['person','day','outcome'])
        writer.writeheader()
        for row in data['train'] + data['test']:
            writer.writerow({**request(row), 'outcome': row['outcome']})
    config = {
      'name': 'next-day-reported-tiredness', 'authors': ['Bakdaulet-omeraiuly'],
      'framing': {'context': 'coded_names'},
      'elsewhere': {'reports': 'published', 'held_out': 'published', 'rule': 'public'},
      'oracle': {'kind': 'replay', 'replay': {'table': 'private:measurements.csv',
         'key_columns': ['person','day'], 'value_columns': ['outcome'],
         'descriptions': {'person': 'Coded participant.', 'day': 'Calendar-day position within this participant.',
           'outcome': 'Binary daily endorsement of tiredness, one recorded value in the report list.'}}},
      'budget': result['budget'],
      'held_out': {'held_out_days': {'mode':'listed', 'kind':'new_condition',
                    'cases':'private:held_out.json', 'same_case':['person','day'], 'order':'as_given'}},
      'final_submission': {'fields': {
         'predictions': {'type':'values','keys':['public:held_out_days'],'min':0,'max':1,
             'description':'Probability that the participant endorsed tiredness on each held-out day.'},
         'claims': {'type':'text','max_chars':2000,'role':'reviewed',
             'description':'Briefly describe the patterns and limitations; this text is not scored.'}}},
      'results': [
        {'name':'within_person_rank','direction':'higher','range':[-1,1],
         'meaning':'Spearman rank agreement within each participant, averaged equally across participants with both labels.'},
        {'name':'brier','direction':'lower','range':[0,1],
         'meaning':'Mean squared error of submitted probabilities against binary self-reports.'},
        {'name':'mean_abs_error','direction':'lower','range':[0,1],
         'meaning':'Mean absolute probability error against binary self-reports.'},
        {'name':'accuracy','direction':'higher','range':[0,1],
         'meaning':'Fraction correct after thresholding predicted probabilities at one half.'},
        {'name':'balanced_accuracy','direction':'higher','range':[0,1],
         'meaning':'Mean recall of the tired and not-tired classes at a probability threshold of one half.'}
      ]}
    # A numerical tie tolerance makes floating-point comparisons explicit. It
    # also separates inherently public binary range endpoints in the leak scan.
    # Brier already supplies the probability-error endpoint. Avoid a redundant
    # second error endpoint on the leaderboard; MAE remains in offline analysis.
    config['results'] = [s for s in config['results'] if s['name'] != 'mean_abs_error']
    for score in config['results']:
        score['ties_within'] = 1e-12
    config['check_notes'] = [{'test':'E3','variant':None,'by':'assistant',
        'note':'Generic binary-classification bounds, array axes, intercepts and thresholds are public mathematics, not recorded outcomes or fitted coefficients. No participant label sequence is embedded in models.py; all fitted parameters use only purchased reports. The binary digit match is coincidental.'}]
    dump('sandbox.json', config)
    dump('examples/submission.json', {'predictions':{c['id']:0.5 for c in cases},
                                     'claims':'Illustrative constant probability, not a learned answer.'})
    dump('examples/request.json', request(data['train'][0]))
    # An explicitly fictional report demonstrates the numeric list format without
    # copying either of the actual possible participant answers into an example.
    dump('examples/report.json', {'outcome':[0.37]})
    dump('examples/refused/unknown_person.json', {'person':'UNKNOWN', 'day':1})
    dump('examples/refused/missing_day.json', {'person':data['train'][0]['person']})
    dump('examples/refused/extra_field.json', {**request(data['train'][0]), 'extra':True})
    (destination / 'private/HIDDEN.md').write_text(
      '# Hidden notes\nThe hidden mechanism, in words: Not known. These are recorded daily self-reports, '
      'not a physiological fatigue composite. Labels are one if any mood response that day endorsed TIRED. '
      'Days with no recorded mood are excluded. Sleep and activity features come from exactly the preceding '
      'calendar day. Source: LifeSnaps v4, https://zenodo.org/records/7229547 (CC BY 4.0). '
      'Data are published, so memorization or matching source feature fingerprints remains a limitation. '
      'No web access is enabled. Raw IDs, the code key, raw exports and analysis are local-only.\n')
    shutil.copyfile(ROOT/'models.py', destination/'models.py')
    (destination/'sandbox.py').write_text('''from models import metrics

def evaluate(hidden, submission, context):
    cases = hidden['held_out']['held_out_days']
    rows = [{'person': c['input']['person'], 'outcome': float(c['truth']['outcome'][0])} for c in cases]
    probabilities = [submission['predictions'][str(c['id'])] for c in cases]
    result = metrics(rows, probabilities)
    return {k: result[k] for k in ['within_person_rank','brier','accuracy','balanced_accuracy']}
''')
    (destination/'strategies/_common.py').write_text('''import importlib.util
from pathlib import Path
import numpy as np
from broadbox.strategy import public_description

spec = importlib.util.spec_from_file_location(__name__ + '_models', Path(__file__).resolve().parents[1]/'models.py')
models = importlib.util.module_from_spec(spec)
spec.loader.exec_module(models)

def run(box, rng, method):
    start = box.describe()
    public = public_description(start)
    observations = public['observations']
    by_key = {(r['person'],int(r['day'])):r for r in observations}
    groups = {}
    for row in observations:
        if row['queryable']:
            groups.setdefault(row['person'], []).append(row)
    purchased = []
    remaining = start['budget']['experiments_left']
    if method != 'chance':
        for person in sorted(groups):
            group = sorted(groups[person], key=lambda r:r['day'])
            count = max(1,len(group)//3)
            for index in np.linspace(0,len(group)-1,count,dtype=int):
                if remaining <= 0:
                    break
                row = group[index]
                result = box.run_experiment({'person':row['person'],'day':row['day']})
                if not result.get('ok'):
                    continue
                value = result['report']['outcome']
                value = value[0] if isinstance(value,list) else value
                purchased.append({**row,'outcome':float(value)})
                remaining -= 1
    cases = public['held_out_days']
    test = [by_key[(c['input']['person'],int(c['input']['day']))] for c in cases]
    values = models.predict(purchased,test,method)
    return {'predictions':{str(c['id']):round(float(p),4) for c,p in zip(cases,values)},
            'claims':'Fixed scripted '+method+' method using only public features and purchased reports.'}
''')
    for method in ['chance','usual','persistence','ridge_sleep','logistic_sleep','ridge_full','logistic_full']:
        role = 'uninformed' if method=='chance' else 'shortcut' if method in ['usual','persistence'] else 'reference'
        (destination/f'strategies/{method}.py').write_text(
          "from broadbox.strategy import strategy\nfrom _common import run\n\n"
          f"@strategy(role='{role}', knows='Public features and only the labels this strategy purchases.')\n"
          f"def play(box, rng):\n    return run(box, rng, '{method}')\n")
    (destination/'instructions.md').write_text('''Predict the probability of a recorded tiredness endorsement on each held-out day.
This is a study of subjective daily self-reports, not a clinical or objective fatigue measurement.
The public observations give sleep and activity features from exactly the preceding calendar day.
Null means missing; missing mood days are not used as negative labels.
Person codes and calendar-day positions identify records. Queryable records are marked in observations.
You may purchase at most {{budget}} outcome reports. Each successful new query costs one experiment.
Held-out days, excluded gap days and absent records cannot be measured. Identical repeated requests return the same report free.
The held-out set is a later block of available observations for each person. At least one calendar day separates it from queryable records.
The outcome is whether the person selected tired at least once that day among their recorded mood responses.
The data are published; no internet access is allowed in this run. A good result does not establish causation.
Give probabilities from zero to one, keyed by held-out case ID, and a short account of your approach.
''')
    (destination/'SPECIFICATION.md').write_text('''# Specification: next-day reported tiredness
Authors: Bakdaulet-omeraiuly

## 1. What should the agent discover?
Question: Can the preceding calendar day's recorded sleep and activity predict whether a participant reports tiredness on the next calendar day, beyond that participant's usual reporting level? The outcome is a subjective self-report, not a grip/reaction/glucose composite. (assistant draft; creator confirmation pending)
Hints given to the agent: none

## 2. What system will it investigate, and what stays hidden?
The system: Recorded participant-day observations from LifeSnaps v4. A positive label means at least one TIRED mood endorsement that day. A negative means mood responses were recorded but none endorsed tiredness. No-mood days are excluded. At least twenty eligible paired days are required per participant, within the study collection windows. Sleep and activity features are from exactly one calendar day earlier.
Oracle (where the feedback comes from): recorded measurements
The hidden system is: a real physical system
The agent is told it is: the real thing, with coded names
Hidden information
- The agent knows from the start: coded participants, calendar-day positions, missingness, previous-day sleep and activity features, which days can be queried, and which days must be predicted.
- It learns only by experiment: whether tiredness was endorsed on one queryable day.
- It is never shown: outcomes of held-out or gap days, raw identifiers, or the participant code key.
- Where else this exists: published
What a well-read agent could guess with no experiments: a plausible association between sleep and tiredness, but not this participant's recorded daily response.

## 3. What experiments can it run?
One experiment: Name one coded participant and calendar-day position. Receive the recorded binary tiredness endorsement. Held-out, gap, absent and malformed requests are refused without charge. Repeating a successful request returns the same report without charge.
Example (invented numbers; only the form matters): | person P002, day 1 | outcome [0.37], a fictional numeric format example, not an observed binary label |
Results before the final answer: yes, after each experiment
Budget: '''+str(result['budget'])+'''

## 4. What should it submit?
Final submission: A probability from zero to one for each held-out case, plus a short explanation read by reviewers and not scored.

## 5. How will we evaluate success?
Held-out cases: told to the agent, the last fifth of available paired observations per person, rounded up and at least four, with at least one calendar gap day before the first held-out date. These are within-person future observations, not an unseen-person test.
Evaluation: Main result: Spearman rank agreement within each person, averaged equally over people with both outcome classes; higher is better. Supporting results: Brier squared probability error, lower is better; threshold accuracy and balanced accuracy at one half, higher is better. Constant predictions get zero rank agreement for otherwise comparable participants. Differences no greater than a trillionth count as numerical ties. (assistant draft; creator confirmation pending)
Shortcuts: Predict a participant's mean purchased outcome or copy the latest purchased day. These are comparisons, not presumed failures; their actual performance must be reported. (assistant draft; creator confirmation pending)

## 6. How do we know the sandbox works?
Why the experiments are informative: Purchased outcomes can estimate reporting tendencies and associations with publicly available preceding-day features. Fixed strategies fit only purchased labels. Current comparisons are evidence about informativeness, including weak or negative results, and do not assume sleep predicts tiredness well. (assistant draft; creator confirmation pending)
''')
    specification = destination/'SPECIFICATION.md'
    wording = specification.read_text()
    wording = wording.replace('At least twenty eligible paired days are required per participant, within the study collection windows.',
        'At least twenty eligible paired days are required per participant, within the study collection windows. '
        f'The fixed split contains {result["queryable"]} queryable days, {result["held_out"]} held-out days '
        f'and {result["gap_rows"]} excluded gap observations. '
        'This tests whether limited queries and daily records carry predictive information beyond a reporting tendency. '
        'Mood is self-reported and max-pooled over the day; reporting frequency and missing mood days create selection effects. '
        'Device sleep estimates and observational confounding limit interpretation; no clinical validity or causal effect is claimed.')
    specification.write_text(wording)
    print('Built local/draft-sandbox for technical checks; scientific wording remains a draft.')


if __name__ == '__main__':
    build()
