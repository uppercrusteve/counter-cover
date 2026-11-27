# counter-cover

「反例要占三成」这句话谁都会说，没人量过。这个工具把它变成两个能跑的数：反例区占正文多少字、已知的十二类图表缺陷被当成几条反例写下来。只认反例区里的提法——正文里顺口说一句「注意标签重叠」不算，因为那正是出事的写法。

拿它审图表和架构类 skill：分数低的地方，就是读者会照着踩的地方。

## 做什么

`score` 读一份 markdown，切出反例区，逐条比对 `defects.json`：

- 反例区 = `## 反例`/`## 常见错误`/`## anti-pattern` 这类标题下的整节（到同级或更高级标题为止），加上 `- ✗`/`- ❌`/`- ×` 开头的列表行
- 每条缺陷要 `must` 全中且 `any` 中一才计命中；只看反例区，正文命中不算
- 两条门：`ratio`（反例字数/正文字数，默认 ≥ 0.30）、`coverage`（命中/总数，默认 ≥ 0.70）
- `score` = 70×coverage + 30×min(ratio/0.30, 1)，封顶 100；只用来排序，判定只走两条门

两条门任一不满足即 `FAIL`，退出码 1，并写明是 `ratio` 还是 `coverage` 没过——这两种病改法完全不同：前者要删正文或补反例，后者要补反例。

内置 12 类缺陷覆盖坐标轴、形状、配色、标签、图例、单位、时间轴、面积编码、图注、Mermaid 糊图。缺陷表是纯 JSON，换领域照着改。

## 怎么跑

```bash
python cover.py score --doc fixtures/good.md          # PASS, 退出 0
python cover.py score --doc fixtures/thin.md --json   # 反例够但太短, 退出 1
python cover.py score --doc my-skill/SKILL.md --min-ratio 0.4 --min-coverage 0.9
```

三个 fixture 分别是：`good.md` 全绿、`thin.md` 覆盖率满分但比例 0.24、`bare.md` 通篇只在正文提过、反例区为零。后者是最常见的失败形态。

```bash
python -m unittest discover -s . -t .
```

退出码：`0` 通过，`1` 不达标，`2` 参数或文件问题。

## 上游

`cathrynlavery/diagram-design`（MIT）提供「规范与反例成对、反例占三成」的做法；`elementalsouls/Claude-BugHunter`（MIT）提供「按缺陷类别建索引」的形态。都只借思路。见 `upstream.md`。

## 许可

MIT，见 `LICENSE`。

## 原创

上游把「反例占三成」写成一句编辑规范，靠人自觉；我们把它拆成可判定的两条门，并且**只认反例区里的提法**——`good.md` 与 `bare.md` 提的是同一批词，一个满分一个零分，区别只在位置。**上游只做到「要求写反例」，我们往前走到「量得出反例够不够」。**
