#!/usr/bin/env bash
set -e
python -m pytest -q
python -m src.gps_qa
