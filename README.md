# Phoenix Autocallable Structured Note Pricer (+ Local LM Studio Structuring Copilot)

[![CI](https://github.com/TurkeyKai/autocallable-phoenix-note-pricer/actions/workflows/ci.yml/badge.svg)](https://github.com/TurkeyKai/autocallable-phoenix-note-pricer/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-Zero-15803d.svg)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/License-MIT-orange.svg)](LICENSE)

> **Memory Coupons, Quarterly Autocall Barrier, European Knock-In Put, Short-Vega Greeks & LM Studio Brief (EN + 中文详解)**  
> Pure-Python Antithetic Monte Carlo pricing engine for **Phoenix Autocallable Structured Notes** (Snowball / Phoenix): values memory coupons, early autocall probabilities, expected life, knock-in loss probability, common-random-number Delta & Vega, and **local LM Studio** structuring desk reviews.  
> 凤凰/雪球自动敲出结构化票据零依赖蒙特卡洛定价器：精确建模记忆票息、季度敲出观察日、欧式敲入下限、期望存续期、空头 Vega 希腊字母，并接入本地 LM Studio 生成结构化产品评审简报。

```bash
PYTHONPATH=src python3 -m phoenix_pricer --coupon 0.108 --vol 0.28 --paths 4000 --report docs/sample_report.html
PYTHONPATH=src python3 -m phoenix_pricer --paths 2000 --lm-studio
PYTHONPATH=src python3 -m unittest discover -s tests -v
```
