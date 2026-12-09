# 2-SAT Sprint：批量可满足性判定器

[![make.fun bounty](https://make.fun/badge/u-bryanphan-the-64-instance-2-sat-sprint-7fea93bb.svg)](https://make.fun/bounty/u-bryanphan-the-64-instance-2-sat-sprint-7fea93bb)
[![rank](https://make.fun/badge/u-bryanphan-the-64-instance-2-sat-sprint-7fea93bb/YUYU276/two-sat-sprint-20261213/rank.svg)](https://make.fun/bounty/u-bryanphan-the-64-instance-2-sat-sprint-7fea93bb/leaderboard)
[![reward](https://make.fun/badge/u-bryanphan-the-64-instance-2-sat-sprint-7fea93bb/YUYU276/two-sat-sprint-20261213/reward.svg)](https://make.fun/bounty/u-bryanphan-the-64-instance-2-sat-sprint-7fea93bb)

针对 make.fun 的 [The 64-Instance 2-SAT Sprint](https://make.fun/bounty/u-bryanphan-the-64-instance-2-sat-sprint-7fea93bb) 制作的**本地候选解**。运行时只需要 Python 3.13 标准库。没有在线提交、官方成绩、隐藏数据或奖金记录。

## 运行

评测机运行根目录的 `main.py`，标准输入和标准输出都不是答题通道：

```sh
python3.13 main.py
```

程序读取 `/input` 中唯一的 `<id>.in`，只写 `/output/<id>.out`。每个实例输出一行大写 `SAT` 或 `UNSAT`。在自己的电脑上，可指定两个**已存在的**目录，避免在系统根目录建文件。下面的例子结果依次为 SAT、UNSAT：

```sh
mkdir -p work/input work/output
printf '2\n2 2\n1 2\n-1 2\n1 2\n1 1\n-1 -1\n' > work/input/demo.in
python3.13 main.py work/input work/output
cat work/output/demo.out
```

## 为什么结果是精确的

对子句 `a OR b` 保存两条蕴含边：`-a → b` 和 `-b → a`。常见实例先尝试给尚未赋值的变量选择出边较少的极性，沿边推出所有被强制为真的文字。**只有找到了完整、一致的推导，才保留这次选择**；遇到矛盾就撤销此次新标记，试相反极性。只出现一种极性的自由变量可直接取使该极性为真的值。

这不是随机猜解。设原公式有解，已有选择对蕴含封闭且不含互补文字。把任一满足赋值改为尊重这些选择，仍是满足赋值：假如原先使某子句为真的文字被改为假，则它的反文字已在选择集中，按蕴含边必然强制该子句另一个文字为真。因此成功的选择不会破坏可满足性；若两种极性分别都推出矛盾，就确实无解。

为防止恶意排列让同一条长链被反复尝试，失败分支按新访问顶点数与其出边数扣除预算。超过预算时，丢弃临时选择，改用整个原图的 Tarjan 强连通分量判定：当且仅当某个文字与其反文字落在同一分量时无解。已保留的传播只扫描每个已选顶点一次，失败预算和一次超额扫描也是线性的；连同后备算法，总时间为每实例 **O(N+M)**，图与工作空间为 **O(N+M)**。整个输入另作一次批量分词。运行过程中没有随机数和网络访问。

## 复验

只跑自造题，无需联网或安装包：

```sh
python3.13 -B tests/check.py
```

从[官方公开开发包](https://make.fun/c/u-bryanphan-the-64-instance-2-sat-sprint-7fea93bb/kit)取出 `examples/` 后，可对照官方原始答案，并重新跑子进程基准：

```sh
python3.13 -B tests/check.py /path/to/unpacked-kit/examples
python3.13 -B tests/bench.py /path/to/unpacked-kit/examples --rounds 7
# 可选；Linux、bubblewrap、/usr/bin/python3.13。直接以真实绝对目录和无参数入口重跑。
python3.13 -B tests/default_mount.py /path/to/unpacked-kit/examples
```

- 官方三个批次共 **76 个实例**全部逐字节匹配。除了临时目录集成测试，也用 bubblewrap 把题目挂到真实 `/input`、把输出挂到 `/output`，无参数启动，每个批次重复两次。
- 总共独立核对 **4,414 个公式**：其中 1,030 个是 1–2 变量全部非空规范子句集合，3,072 个小随机公式另用真值表穷举，其余包含官方实例、近临界随机、2,000 变量深链、互补文字构成的大强连通分量、两个 48,000 子句批次以及故意触发回退的公式。大型用例由独立编写的双遍 Kosaraju 核对；有构造答案的还另与构造预期比对。独立基线并非官方实现。
- Python 3.13.5 / Linux x86-64，候选及对照各预热一次，再交错运行七次；下表为子进程 CPU 中位数，**包含冷启动和文件 I/O**，未扣除空进程开销。最小样例几乎只测启动，本轮对照反而略快。

| 批次 | 公式数 | 候选 CPU | 双遍基线 CPU | 候选墙钟中位数 |
|---|---:|---:|---:|---:|
| 官方示例 | 2 | 15.7 ms | 13.4 ms | 15.9 ms |
| 官方 p1 练习 | 64 | 37.2 ms | 66.6 ms | 37.5 ms |
| 官方 p2 长链 | 10 | 35.6 ms | 63.5 ms | 36.1 ms |
| 合成最大单例规模（共 48,000 子句） | 4 | 33.5 ms | 78.8 ms | 33.8 ms |
| 合成满批量（共 48,000 子句） | 64 | 34.9 ms | 77.0 ms | 35.3 ms |

原始记录：`verification/bench.json`（逐次 CPU/墙钟）、`verification/test-final.txt`、`verification/default-mount.txt`、`verification/sources.json`（套件和官方题文件哈希）。这些是本机实测，不是主办方计时、名次或对隐藏测试的保证。

## 报名状态与范围

[主办方要求](https://make.fun/api/competitions/u-bryanphan-the-64-instance-2-sat-sprint-7fea93bb/requirements)在 2026-12-09 查得：报名费 **每账户 1.06 USDC**，截止 **2026-12-13 09:00 UTC（北京时间 17:00）**。隐藏测试共十批，每批墙钟上限 0.75 秒，含解释器启动。必须全部答对才参与速度排名。本包是可运行、可复验的源代码，**不是**正式报名封包或获奖资格凭证；未访问私人会话日志，未发布仓库、签名、付费或提交。官方公开题仅保留校验值和下载入口，不再分发原包。

许可证：MIT，见 [LICENSE](LICENSE)。
