# Task Template

## Task ID

TXXX

## Goal

Explain the small, concrete goal.

## Context

Relevant docs and files.

## Plan

1. ...
2. ...
3. ...

## Files to change

- ...

## Validation

- `python -m compileall apps packages tests`
- `pytest -q`
- Frontend build if dashboard changed

## Invariant check

Confirm no direct browser operation, no DOM selectors, MySQL preserved, BrowserBridgeClient boundary preserved, no unauthorized framework introduced.
