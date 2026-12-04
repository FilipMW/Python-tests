"""Load tests, laid out like a k6 project:

  config.py     run options from env vars (scenario, users, the journey's probabilities)
  scenarios.py  load profiles: load and stress, as Locust LoadTestShape classes
  functions/    one function per user step: send the request, check it, return data for the next step
  helpers/      randomness and per-stage statistics
  journeys/     locustfiles, one per system under test
  thresholds.py k6-style pass/fail limits as command-line options
"""
