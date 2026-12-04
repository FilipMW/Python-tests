"""Load tests, laid out like a k6 project:

  config.py     run options from env vars (login chance, conversion rate, ...)
  functions/    one function per user step: send the request, check it, return data for the next step
  helpers/      randomness and small maths
  journeys/     locustfiles, one per scenario
  thresholds.py k6-style pass/fail limits as command-line options
"""
