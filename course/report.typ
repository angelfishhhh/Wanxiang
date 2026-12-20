#set document(title: "次日光伏功率预测：滚动评测与历史偏差校准", author: "随机过程课程项目组")
#let ink = rgb("#173147")
#let teal = rgb("#006e66")
#let pale = rgb("#e6f3ef")
#let slate = rgb("#485f70")
#let rust = rgb("#a34b22")
#let hair = rgb("#d5e1e3")
#let small(body) = text(size: 8.6pt, fill: slate, body)
#let label(body) = text(size: 9pt, weight: "bold", fill: teal, body)
#let sub(body) = block(above: 12pt, below: 5.5pt, text(size: 13pt, fill: ink, weight: "bold", body))
#let title(k, t) = [
  #label(k)
  #v(3pt)
  #text(size: 21pt, weight: "bold", t)
  #v(5pt)
]
#let note(body) = block(width: 100%, fill: pale, inset: (x: 11pt, y: 9pt), above: 8pt, below: 8pt, body)
#let cap(body) = block(above: 3pt, below: 8pt, small(body))
#let tab(cols, ..items) = {
  set text(size: 9pt)
  set par(leading: 4pt)
  table(columns: cols, stroke: none, inset: (x: 6pt, y: 6pt),
    align: (x,y) => if x == 0 {left + horizon} else {right + horizon},
    fill: (x,y) => if y == 0 {ink} else if calc.odd(y) {rgb("#f0f5f6")} else {white},
    ..items.pos().enumerate().map(((i,c)) => if i < cols.len() {
       text(white, weight: "bold", c)
    } else {c}))
}
#let b(t) = text(weight: "bold", fill: teal, t)
#let url = "https://github.com/angelfishhhh/Wanxiang"
#set page(paper: "a4", margin: (x: 19mm, top: 21mm, bottom: 20mm),
  header: [
    #small[随机过程　/　期末实验报告] #h(1fr) #label[光伏功率预测　·　2026.12]
    #v(2pt)
    #line(length: 100%, stroke: 0.65pt + hair)
  ],
  footer: [
    #line(length: 100%, stroke: 0.65pt + hair)
    #v(3pt)
    #small[#link(url)[angelfishhhh / Wanxiang]　·　实验记录] #h(1fr)
    #context label[#counter(page).display("01")　/　#counter(page).final().first()]
  ])
#set text(font: ("Arial", "Microsoft YaHei", "SimSun"), size: 10.8pt, fill: ink, lang: "zh")
#set par(leading: 6.8pt, justify: true)
#set block(spacing: 7pt)
#show raw: set text(font: ("Consolas", "Microsoft YaHei"), size: 9pt)

#title[研究概览　/　单站复现与三站验证][次日光伏功率预测]
#text(size: 15pt, fill: teal)[滚动评测、辐照场景与历史偏差校准]
#v(6pt)
给定过去的功率和气象信息，能否一次性预测未来一天的功率曲线？先在 PVOD 单站复现明月·万象路线 B，考察模型误差如何随预报辐照水平变化。随后在三个模拟场站研究两个问题：相似日能否改善固定斜率预测？近期偏差方向一致时，是否应该加大校准？

#note[
  #b[主要发现]　PVOD 上，AutoRidge 的测试 MAE 比前一日同刻法低 6.00%。模拟场站上，相似日与历史校准方案把三站平均 nMAE 从 1.8383% 降至 1.7387%。但按偏差方向调节校准强度没有超过固定强度，A 站也出现退化。
]

#sub[两套数据各回答什么问题]
#tab((1.2fr,1fr,1fr,1.05fr),
  [评测对象],[信息范围],[评测规模],[主要指标],
  [PVOD · station00],[历史功率],[32 个测试窗],[MAE、RMSE],
  [模拟站 A、B、C],[7 日历史及预报],[12 个本地样本],[三站平均 nMAE],
)
#cap[两套数据均为 15 分钟间隔，每次输出 96 点。PVOD 使用源数据功率尺度，模拟站以 MW 计量并按装机容量归一化；两项分数不能直接比较。]

#sub[三站的误差变化]
#let deltaBar(site, val, color, len) = grid(columns: (49pt, 1fr, 76pt), gutter: 10pt,
  align(left + horizon, site),
  align(left + horizon, block(width: 100%, height: 7pt, fill: rgb("#eff3f4"), block(width: len, height: 7pt, fill: color))),
  align(right + horizon, text(fill: color, weight: "bold", val)))
#deltaBar([A 站],[+0.2584],rust, 51.68%)
#deltaBar([B 站],[−0.4698],teal, 93.96%)
#deltaBar([C 站],[−0.0875],teal, 17.50%)
#cap[相对学生包原版岭回归的 nMAE 变化，单位为百分点。线长表示差值大小，绿色为误差下降，橙色为误差上升。]
#sub[小组分工与版本]
#b[GitHub 交付账号]　angelfishhhh（个人 Fork）#linebreak()
#link(url)[#text(teal)[https://github.com/angelfishhhh/Wanxiang]]　#small[实验入口位于 course/]

#table(columns: (1fr, 3.45fr), inset: 6pt, stroke: (x: none, y: 0.5pt + hair),
  [*账号*],[*按计划分配的模块与交付物*],
  [angelfishhhh],[路线 B 双模型复现、结果核对、环境说明、报告整合与仓库维护。],
  [HeHuMing],[随机森林对照、场景划分、逐窗误差表与困难时段分析。],
  [yyh040916],[原版基线、相似日与残差校准算法、消融和离线接口测试。],
)
#cap[上述分工对应仓库模块，提交账号用于记录模块归属。]
#sub[阅读路径]
第 2 页给出工作流及双模型复现，第 3 页分析误差，第 4–5 页解释自主算法和验证结果，第 6 页列出复现条件与参考资料。

#pagebreak()
#title[第一题　/　Agentic Workflow][在相同预测起点比较两种方法]
#sub[数据准备与预测信息]
采用路线 B 的滚动评测示例 \[1\]。原始 station00.csv 有 28,896 行。按时间排序并保留重复时刻的第一行，在最后一个缺口后截取连续的 15,802 行，不插值。起止为 2018-12-31 01:30 至 2019-06-13 15:45。数据未确认时区与功率单位，图表沿用原值。

在起点 $t$，历史功率和已发生的实测气象可用，未来的实测值不可用。文件中的 NWP 预报没有发布时间记录。本题两种适配器均只使用历史功率。SeasonalNaive 复制前一天同刻值，AutoRidge 对滞后特征做带二次惩罚的回归。

#sub[按时间顺序调参、选型、评测]
#tab((1.05fr,1.5fr,1.6fr,0.83fr),
 [阶段],[开始时间],[结束时间],[行数],
 [训练 60%],[2018-12-31 01:30],[2019-04-08 19:30],[9,481],
 [验证 20%],[2019-04-08 19:45],[2019-05-11 17:30],[3,160],
 [测试 20%],[2019-05-11 17:45],[2019-06-13 15:45],[3,161],
)
每次预测及推进 96 点。在训练段内用 91 个滚动窗口、3 次候选搜索确定岭回归参数。选中滞后 96、无截距、惩罚系数 4.5620，内层 MAE 为 0.2137。验证集按 MAE 排名，保留前两名。测试前以固定配置在训练与验证历史上重拟合，此后参数冻结，下一窗口可使用已发生的观测。验证和测试各有 32 个完整窗口，末尾不足 96 点的部分不计。

#tab((1.5fr,.78fr,.95fr,1fr,1fr),
 [方法],[验证排名],[验证 MAE],[测试 MAE],[测试 RMSE],
 [AutoRidge],[1],[0.4993],[#b[0.3504]],[#b[0.6973]],
 [SeasonalNaive],[2],[0.5082],[0.3727],[0.7758],
)
#align(center, image("results/q1_first.png", width: 94%))
#cap[图 1　首个测试窗口，5 月 11 日 17:45 至 12 日 17:30。深蓝为实测，橙色虚线为前一天同刻法，绿色为岭回归。横轴为数据文件时间。]
实测峰值 4.1871 出现在 02:30，两模型的峰值分别滞后 45 和 75 分钟。首窗 MAE 分别为 0.7032 与 0.6989，差距很小。全测试集改善 6.00% 是跨窗口平均效果，并不保证峰值时间更准。

#pagebreak()
#title[第二题　/　方法对照与误差解释][辐照水平变化时，模型排序如何变化？]
加入 AutoRandomForest，三种方法均基于功率历史。用相同的切分与 91 个内层窗口，每个可调模型搜索 3 次，保留全部 3 个候选方法。随机森林固定 32 棵树和种子 42，训练内选得最大深度 6、叶节点最小样本数 12。逐起点、时刻和步长核对真值，原双模型结果与第一题一致。

取训练段内与测试首点同为 17:45 开始的 98 个完整窗口，计算每窗 96 点预报总辐照均值，其中位数为 145.6857。低于阈值记为低组，其余为高组。该规则只用于分层评估，不能据此断言真实天气状态。误差定义为预测减实测，MAE 为绝对误差均值，RMSE 为逐点平方误差均值的平方根。

#tab((1.45fr,1fr,1fr,1fr,1fr),
 [方法],[高组 MAE],[高组 RMSE],[低组 MAE],[低组 RMSE],
 [SeasonalNaive],[0.3617],[0.7604],[#b[0.4795]],[0.9113],
 [AutoRidge],[#b[0.3278]],[#b[0.6581]],[0.5681],[0.9999],
 [AutoRandomForest],[0.5040],[0.7416],[0.6113],[#b[0.8743]],
)
#cap[高组 29 窗、2,784 点；低组 3 窗、288 点。全样本随机森林的 MAE 为 0.5140，RMSE 为 0.7550。均值按点计算，含零功率时段。]
高组中岭回归在 17 个窗口优于前一天同刻法。低组中只有 1 个窗口如此，且三法平均偏差均为正。低组若重视大误差，随机森林的 RMSE 更低，但其全样本 1,323 个实测零功率点的 MAE 为 0.3062，明显高于岭回归的 0.0016。仅凭三个低组样本不宜确定切换策略。

#align(center, image("results/q2_case.png", width: 88%))
#cap[图 2　按三种方法窗口 MAE 的均值选取最大者（0.7976），覆盖 6 月 3 日 17:45 至 4 日 17:30。上图为功率，下图为预报与实测辐照，均沿用原数据尺度。]
6 月 4 日 06:15 实测功率为 0.4008，三法依次预测 3.6246、3.5579 和 3.5976。前一天同时刻仍有较高功率，且当时段预报辐照 606.31、实测仅 75。历史模式延续与突降不符，可能解释共同高估。天气对照是事后诊断，不能把误差归因于模型使用了错误预报。

#pagebreak()
#title[第三题　/　研究设计][近期误差的方向能否指导次日校准？]
模拟站 A、B、C 的容量分别为 8、15、25 MW。天气状态按日演变，状态和转移概率均未知 \[2\]。用相似日估计预报辐照与功率的关系，再检验近期偏差是否延续。若符号反复改变，直接外推平均偏差可能引入噪声。我们检验两个假设：历史校准能否降低误差；偏差方向越一致时，保留更多校正量能否进一步改善预测。

#sub[1　估计每天的辐照响应]
以 $x$ 表示预报辐照除以 1,000，$y$ 表示实测功率除以该站装机容量。B0 为前一天同刻功率。B1 为学生包原版按站岭回归，使用全部训练点拟合无截距斜率，分母加 1。自主方法改为给每个训练日 $d$ 估计斜率：
$ beta_d = (sum_t x_(d,t) y_(d,t)) / (sum_t x_(d,t)^2 + 10^(-8)). $
仅保留 96 点齐全、前一日连续且 $sum_t x_(d,t)^2 > 0.05$ 的训练日，避免极暗日期的系数不稳定。每站单独建库。预测时只从训练库检索，不向其中增添当前样本。

#sub[2　寻找预报和前一日状况都相似的日子]
日向量的前五维分别为预报辐照 $x$ 的正值均值、峰值、二阶差分绝对值之和与全天总量之比、正值点数 $L$ 和全天预报均温。各维依次除以 0.08、0.15、0.035、8、15，防止量纲主导距离。第六维用前一日实测总辐照之和除以 $100 L$，再乘 $48/L$，其中 $L$ 取前一日正预报点数，至少取 1。它描述近期光照水平，不能当成已观测到的隐状态。

在相同场站以欧氏距离选出 24 个相似日，取日斜率的中位数 $b$，减弱极端日期影响。C0 直接用 $b$。预测日所用实测信息截至前一日结束，96 个预报点在预测开始时一次性给出。

#sub[3　对近期偏差做有限校正]
七天历史可构成六组连续日对。为后六天分别计算实测日斜率与相似日斜率之差，截断至 $[-0.3, 0.3]$，极暗日置零，记作 $r_j$。从昨天向前计 $j=0,…,5$，按 $0.7^j$ 归一化加权，记加权平均为 $E_w$。
$ delta = E_w (r), quad a = abs(delta) / (E_w (abs(r)) + 10^(-8)). $
#note[
  #b[M0　固定强度]　采用 $b + 0.1 delta$。#linebreak()
  #b[M1　方向一致性]　采用 $b + 0.1 a delta$。正负偏差相互抵消时 $a$ 变小。#linebreak()
  最终斜率乘各时刻预报 $x$，截断到 $[0,1]$ 后乘容量。所有站、所有样本使用这一规则。
]

#sub[4　怎样区分各部分的效果]
B1 与 C0 的差异衡量从全局斜率改为相似日估计后的整体变化。C0 与 M1 共用相似日，只有近期校正项不同。M0 与 M1 的唯一区别是系数 $a$。若 M1 无法优于 M0，就不能仅凭它超过原版基线，断言偏差方向具有额外预测价值。

#pagebreak()
#title[第三题　/　验证与消融][平均误差下降，但三个站的收益不同]
在 2025 年 6、9、11 月分别用此前全部数据拟合，各月 1–8、9–16、17–24 日分块，前 7 天预测第 8 天。共 27 个开发样本。比较 5 种邻居数、4 种前日特征权重和 3 种增益，按 M1 平均 nMAE 选出 24、1、0.1，开发值 3.0152%，B1 为 3.2275%。相同邻居数和增益下移除前日特征，M1 为 3.1441%。开发分数用于选参，不代表盲测表现。

固定参数后，按原版驱动在 1 月 1 日至 11 月 29 日训练，验证 12 月 7、15、23、31 日。每站 384 点，包含夜间。每站 nMAE 为 MAE 除以装机容量再乘 100%，最终对三站等权平均。

#tab((1.16fr,.87fr,.87fr,.87fr,.87fr,.87fr),
 [nMAE（%）],[B0],[B1],[C0],[M0],[M1],
 [A　8 MW],[1.9538],[1.8259],[2.0993],[2.0878],[2.0843],
 [B　15 MW],[2.0780],[2.0220],[1.5733],[1.5472],[1.5522],
 [C　25 MW],[3.3862],[1.6672],[1.5877],[1.5720],[1.5797],
 [*三站均值*],[2.4727],[1.8383],[1.7534],[#b[1.7357]],[*1.7387*],
)
#cap[表中 M1 是提交算法。相对 B1 降低 0.0996 个百分点，约 5.42%，但仅在 12 个样本中的 6 个胜出。B 站降幅最大，为 0.4698 个百分点；A 站上升 0.2584 个百分点。]

#sub[两个假设得到不同程度的支持]
相似日估计 C0 已比 B1 降低 0.0849 个百分点。加入 M1 校准后，相对 C0 再降 0.0147 个百分点，12 例中改善 7 例。固定强度 M0 反而比 M1 低 0.0031 个百分点。偏差方向一致性不足以证明校正会更准，保留原定算法，不用验证结果重选版本。

事后用一致度 0.5 分组。方向较一致的 4 例中，M1 相对 C0 降低 0.0316 个百分点；其余 8 例降低 0.0063 个百分点。两组难度和例数不同，这一观察只能作为后续扩大验证的线索。

#align(center, image("results/q3_examples.png", width: 97%))
#cap[图 3　12 月 31 日两站的本地预测。深蓝为实测，橙色虚线为 B1，绿色为 M1。横轴为当地时刻。]
A 站的偏差一致度接近 1，斜率虽从 0.9418 下修到 0.9300，仍远高于事后按真值估计的 0.7504。nMAE 从 1.5097% 升至 2.5298%。B 站预测峰值由 7.23 升至 7.95 MW，更接近实测 8.75 MW。每站只验证四天，季节、站点与隐状态变化均可能改变结论。

#pagebreak()
#title[复现附录　/　数据、软件与证据][如何核对实验结果]
#sub[版本与环境]
Windows 11，Intel Core i9-14900HX，CPU 运行。Python 3.12.15、uv 0.13.1。上游起点 #raw("065315cc5542dcdc6963332a47c5f21e691dbae8")。路线 B 使用仓库锁定版本的评测子集，主要包括 mlforecast 1.0.2、statsforecast 2.0.2、scikit-learn 1.6.1、Optuna 4.5.0、Matplotlib 3.10.6。第三题独立环境仅需 NumPy 1.26.4 和 pandas 2.1.4。完整安装与命令见 #raw("course/README.md")。

#sub[复现顺序]
#table(columns:(0.86fr,3.25fr),inset:7pt,stroke:(x:none, y:0.5pt + hair),
 [*模块*],[*从仓库根目录运行，先按说明安装对应依赖*],
 [第一题],[#raw("python course/pvod/reproduce.py") #linebreak() 原版入口使用 station00.csv，h、step 和季节长度均为 96，context 为 672，top-k 为 2，绘图种子为 42。],
 [第二题],[#raw("python course/pvod/compare.py") #linebreak() #raw("python course/pvod/scenarios.py") #linebreak() 三模型取 top-k 3，验证两次运行的重合预测，按训练阈值分组。],
 [第三题],[将原包 train.csv 放入 #raw("course/student/")，进入该目录。#linebreak() #raw("python evaluate.py")　→　#raw("python evaluate.py --final") #linebreak() #raw("python run.py")　→　#raw("python check.py")],
)
#cap[AutoML 的 Optuna 采样器使用锁定版本默认种子 0。岭回归 3 次候选的内层分数依次为 0.2239、无穷大、0.2137。第二次候选没有有效输入特征，被搜索器排除。]

#sub[离线接口与可复核性]
评测驱动保持原件。训练函数只接收传入的数据。预测函数只接收本站 672 行历史和 96 行预报，按原顺序返回有限的 96 个 MW 值。对 1,152 个本地点检查了维度、容量范围、换序重放、拟合状态不变及文件输入输出。正式盲测由教师以全部公开训练数据拟合，再评估每站 12 个新样本，本报告没有使用盲测数据。

运行后生成的完整逐点文件位于路线 B 的 outputs 目录。交付的 #raw("course/results/") 保存排名、场景表、逐窗指标、诊断图及逐站消融。主结论均取自这些本地记录。

#sub[资料与方法来源]
#small[\[1\] SLAI-wanxiang-automl，#link("https://github.com/SLAI-wanxiang-automl/Wanxiang/tree/065315cc5542dcdc6963332a47c5f21e691dbae8/packages/energy-expert")[明月·万象，energy-expert 路线 B]，2026。使用其 PVOD 示例、模型适配器与滚动评测框架。#linebreak()
\[2\] 《随机过程期末作业》、课程通知及 Wanxiang_PV_Student 学生包，2026。数据、评分定义、固定驱动与 B0/B1 来自课程材料。场景诊断、相似日校准和消融脚本为本次新增。]
