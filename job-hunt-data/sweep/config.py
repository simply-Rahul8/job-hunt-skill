"""Where your data lives and the search settings the sweep scripts share (from checkpoint.json preferences)."""
import json, os
HOME = os.environ.get('JOB_HUNT_DATA') or os.path.join(os.path.expanduser('~'), 'job-hunt-data')
load = lambda name: json.load(open(os.path.join(HOME, name), encoding='utf-8'))
CP, PROFILE = load('checkpoint.json'), load('profile.json')
PREF = CP['preferences']
CITY = PREF.get('city', 'Hyderabad')
CITY_FULL = PREF.get('city_full') or CITY + ', India'   # free-text location for career-site APIs
MAX_EXP = PREF.get('max_exp_years', 3)                  # first stated experience minimum must be <= this
MIN_EXP = PREF.get('min_exp_years', max(0, MAX_EXP - 1))
