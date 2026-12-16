# 收缩压和认知表现有什么关系？

这是一项可复现的横断面练习，使用美国 CDC 公开的 NHANES 2011–2014 两轮调查。研究单位是人群，不能输入个人病历或预测阿尔茨海默病。数据中没有本项目要分析的阿尔茨海默病发病结局。

## 先看结果

年龄至少 60 岁、体检权重大于零的受访者共 3,472 人。下表报告同次体检的平均收缩压每高 10 mmHg，两种测验的估计平均分差，括号内为调整模型的近似 95% 置信区间。两种测验计分单位不同，不能直接比较系数大小。

| 测验 | 有效人数 | 未调整 | 调整年龄、性别、教育和调查周期后 |
|---|---:|---:|---:|
| CERAD 延迟回忆，答对的词数 | 3,025 | −0.137 | −0.058（−0.111 至 −0.005） |
| 数字符号替换，正确数 | 2,920 | −1.492 | −0.684（−1.047 至 −0.322） |

调整后，两项关联都减弱。进一步要求至少两次有效血压读数时，调整后系数分别为 −0.060 和 −0.677。这个对照只说明本次结果对读数筛选规则的敏感程度。一次体检不能代表长期血压，分析也没有充分控制用药、基础疾病、视力、语言等因素。数据来自美国，存在选择性缺失。不能由此断言降压将提高多少分、推断因果关系或对个人提供用药建议。

## 本地复现

在 `studies/blood-pressure` 目录运行下列命令。推荐 Python 3.12。首次运行从 CDC 下载 6 个公开 XPT 文件到 data 目录，约 12 MB，之后使用缓存。无需注册。下载不顺时可重试，已完成的文件会保留。每个文件均核对 SHA-256，若数据版本变化，先核实官方说明。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python study.py
.venv/bin/python -m unittest -v
```

Windows 下先运行 `py -3.12 -m venv .venv`，后续命令中的解释器换成 `.venv\Scripts\python.exe`。若已装 uv，也可以直接用 `uv run --python 3.12 --with-requirements requirements.txt study.py`。

## 核对分析

- 同一调查周期内按 SEQN 一对一连接人口学、血压和认知数据。保留完整抽样设计，子群外的观测对线性化方差贡献记为零。
- 收缩压为 BPXSY1 至 BPXSY4 所有非缺失读数的算术平均。min_reads 等于 1 是主分析，等于 2 是敏感性分析。零分和缺失值分别处理。
- CFDCSR 和 CFDDS 各自选取有效样本。未调整和调整模型均限制为同一批有完整协变量的人。RIDAGEYR 按连续变量处理，80 岁及以上在公开数据中合并为 80。教育 DMDEDUC2 按 5 类处理，性别使用 RIAGENDR。
- results.csv 的 n 为未加权人数，beta 为加权线性回归系数，se 是基于 SDMVSTRA 和 SDMVPSU 的 Taylor 线性化标准误，low 和 high 是区间上下限。使用 WTMEC2YR / 2，按抽样单元数减分层数计算设计自由度 df。探索性区间未做多重比较校正，不能当成独立验证。
- test_study.py 用手算分层样例验证方差聚合，并用另一种加权最小二乘解法核对所有系数。正式研究前建议再用 R survey 包独立验证标准误和缺失机制。

## 下一次可以贡献什么

1. 在改代码前写下预期。把 2011–2012 和 2013–2014 分开跑，查看方向是否一致。在单周期模型中去掉常数周期列，并使用当期体检权重。
2. 用 AI 帮你拟测试用例，人工检查零分、缺失、单次测量和重复连接。只传字段字典和模拟数据。

## 数据文档

[认知测试 2011–2012](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2011/DataFiles/CFQ_G.htm) · [认知测试 2013–2014](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2013/DataFiles/CFQ_H.htm) · [血压](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2013/DataFiles/BPX_H.htm) · [人口学资料](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2013/DataFiles/DEMO_H.htm) · [权重](https://wwwn.cdc.gov/nchs/nhanes/tutorials/weighting.aspx) · [方差](https://wwwn.cdc.gov/nchs/nhanes/tutorials/varianceestimation.aspx)

本项目只用于统计学习。遵守 CDC 公开数据使用要求，不尝试识别受访者，不上传家庭健康资料。
