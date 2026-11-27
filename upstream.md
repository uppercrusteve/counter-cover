# upstream

两个来源，都是思路级借鉴，无代码搬用。

## cathrynlavery/diagram-design — MIT

- 借：规范与反例成对写、反例要占到三成左右、52 类图形各给自包含样本。
- 没借：HTML/SVG 样本本身、反 Mermaid 的立场（这里只是把「Mermaid 糊图」列成一类缺陷）。
- 许可 MIT。若将来要搬其样本文件，需保留版权声明；本轮无搬用。

## elementalsouls/Claude-BugHunter — MIT

- 借：「按缺陷类别建索引，正文另存」的语料组织方式。
- 没借：681 条报告、24 类漏洞分类法（安全域特有）。
- 许可 MIT。

## 差异

上游的反例靠写作者自觉，本工具把它们变成 12 条可机判的谓词，并强制要求出现在反例区。`defects.json` 的 `must`/`any` 两段就是判据，可整体替换成别的领域。
