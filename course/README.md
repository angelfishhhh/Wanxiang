# 随机过程期末实验 · 次日光伏功率预测

[实验报告 PDF](report.pdf) · [汇报 PPT](万象光伏日前功率预测｜随机过程期末汇报.pptx) · [报告源文件](report.typ) · [结果表与图片](results/) · [第三题预测入口](student/solution.py)

本目录对应 [angelfishhhh/Wanxiang](https://github.com/angelfishhhh/Wanxiang) 个人 Fork。上游实验起点为 [065315c](https://github.com/SLAI-wanxiang-automl/Wanxiang/tree/065315cc5542dcdc6963332a47c5f21e691dbae8)。保留上游评测代码，课程新增代码与产物放在本目录。下文路径均相对于仓库根目录或解压后的同级目录。

| 任务 | 模块分工 | 入口与核对依据 |
| --- | --- | --- |
| 第一题 | angelfishhhh · 双模型复现、环境与报告整合 | [复现脚本](pvod/reproduce.py)、[验证排名和测试误差](results/q1_scores.csv)、[首个测试窗口](results/q1_first.png) |
| 第二题 | HeHuMing · 三方法对照、场景分析和案例诊断 | [模型比较](pvod/compare.py)、[分组及绘图](pvod/scenarios.py)、[场景误差](results/q2_scenarios.csv)、[最大误差窗口](results/q2_case.png) |
| 第三题 | yyh040916 · 相似日校准、消融和离线验证 | [评测](student/evaluate.py)、[原版基线](student/baseline.py)、[逐站结果](results/q3_sites.csv)、[接口检查](student/check.py) |

各模块按计划分工归档。个人 Fork 的提交署名对应模块责任账号。

## 第一、二题 · 路线 B

复现环境为 Windows 11、Python 3.12.15、uv 0.13.1、CPU。以下命令在 PowerShell 中执行。首次安装需要可用的软件包源。仅安装本次用到的依赖和上游本地包，不需要大语言模型、云端 API、GPU 或额外模型权重。

```powershell
uv venv --python 3.12 .venv
$pv = (Resolve-Path .\.venv\Scripts\python.exe).Path
uv pip install --python $pv -r course/pvod/requirements.txt
uv pip install --python $pv --no-deps -e packages/energy-expert
& $pv course/pvod/reproduce.py
& $pv course/pvod/compare.py
& $pv course/pvod/scenarios.py
```

- 数据取自 [station00.csv](../packages/energy-expert/dataset/PVOD/station00.csv)，处理规则见[数据说明](../packages/energy-expert/dataset/PVOD/README.md)。第一题直接调用上游 `examples/pvod_models_pipeline.py`。第二题复用同一加载器、模型工厂、`train_validation_test` 和结果写出器。两个脚本输出分别在 `packages/energy-expert/outputs/q1` 与 `q2`，均可重新生成。
- 公共参数为 60/20/20 时间切分，`h=step=season_length=96`、`context=672`、`num_samples=3`，第一题 `top_k=2`、第二题为 3。Optuna 使用 mlforecast 1.0.2 默认 TPE 种子 0，绘图种子 42。为控制 91 个内层窗口的 CPU 成本，第二题将森林限定为 32 棵树、种子 42、单线程，搜索深度 3–8、叶节点最少样本 4–24。两次实验均只比较单模型。
- `selection.json` 记录边界和选参，`test_comparison_forecasts.csv` 保存含集成在内的全量逐点预测。只需重画第一题时可运行 `reproduce.py --summarize-only`，需保留原始输出。第二题分析脚本会核对重合模型、完整窗口和逐点误差。
- 第一题的测试 MAE 为 AutoRidge 0.350358、SeasonalNaive 0.372719。第二题 AutoRandomForest 为 0.514031。训练期同起点窗口辐照均值的中位数为 145.6857，测试期低组仅 3 窗。详见[逐窗分组](results/q2_windows.csv)、[困难窗口明细](results/q2_case.csv)和[零功率诊断](results/q2_zero_power.csv)。

## 第三题 · 学生包与离线接口

从教师发放的学生包把原始 `train.csv` 放到 `course/student/train.csv`，与原版 [run.py](student/run.py) 同级。该数据没有打入公开仓库或交付压缩包。无需放置任何盲测数据。课程提供的 `solution.py` 原样保存为 `baseline.py`，新增预测代码为 `solution.py`。两者均只需 NumPy 和 pandas，绘图另用前两题环境。

```powershell
uv venv --python 3.12 course/student/.venv
$student = (Resolve-Path .\course\student\.venv\Scripts\python.exe).Path
uv pip install --python $student -r course/student/requirements.txt
Push-Location course/student
& $student run.py
& $student evaluate.py
& $student evaluate.py --final
& $student check.py
Pop-Location
# 可选，用第一、二题的环境生成报告图 3
& $pv course/student/diagnostics.py
```

| 版本 | 内容 | 本地三站平均 nMAE |
| --- | --- | ---: |
| B0 | 前一天同刻 | 2.4727% |
| B1 | 原版按站岭回归 | 1.8383% |
| C0 | 相似日中位斜率 | 1.7534% |
| M0 | C0 加固定强度校正 | 1.7357% |
| M1 | C0 加偏差一致性校正，提交版本 | 1.7387% |

`run.py` 只打印 B0 和当前 solution。[原始运行记录](results/q3_original.txt)与[全方法同样本对照](results/q3_sites.csv)保留了 B1。下列数字均为本地验证，不代表正式盲测。

1. 开发阶段按 6、9、11 月月初冻结训练库，预测各月 8、16、24 日，每站 9 例。网格为邻居数 8/12/16/24/48、前日权重 0/0.5/1/2、增益 0.10/0.25/0.50，按 M1 平均误差择优。见[开发网格](results/q3_dev.csv)和[选定方案逐例结果](results/q3_dev_cases.csv)。
2. 固定 24 个邻居、前日权重 1、校准增益 0.1。使用 1 月 1 日至 11 月 29 日拟合，预测 12 月 7、15、23、31 日。每站四个样本、每个 96 点，夜间同权。见[逐例消融](results/q3_cases.csv)和[同日两站对照](results/q3_examples.png)。M0 略好于 M1，保留事先选定的 M1。
3. 自测脚本检查原版驱动哈希、输出形状和容量、逐例误差、换序一致性与模型不变性，并在临时目录用本地留出样本模拟文件接口。正式入口为进入 `course/student` 后执行 `python run.py 输入目录 输出文件.csv`。输入目录含教师生成的 `history.csv` 与 `forecast.csv`，程序只在训练集和本样本可用信息上计算。

**校验值（SHA-256）**

- 原始 `run.py` 为 `707fcc7cef9b00340715a107bdee42982b26ab0ae95f6ff0ac5e788cb762108d`。
- 原始 `train.csv` 为 `31688eb558c9122e65b9626cdd1c464d13d767d589b6823dc4428dcb6df8b30a`。

## 报告和打包

报告为固定版本，重跑脚本只更新结果和插图。使用 Typst 0.15.2、Arial 和微软雅黑排版，修改源文稿后可用 `typst compile course/report.typ course/report.pdf` 重建。未改动的上游许可证保留在 `packages/energy-expert` 中。

在完整 Git 仓库根目录执行以下命令，从指定提交导出代码、评测包、报告和结果。归档仅包含受版本管理的文件，不包含学生包数据、私钥和本地环境。

```powershell
git archive --format=zip --output=../Wanxiang-course.zip HEAD course packages/energy-expert
```
