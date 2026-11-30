---
name: academic-paper-review
description: 为学术会议审稿论文成符合我个人风格的英文审稿：从每个论文目录的 PDF 提取正文、读 HotCRP 表单字段定义、参考已有手写审稿样本，产出每篇一个 md 文件。当用户要求"帮我审稿/生成 review/写 PC 审稿"、或提到 HotCRP、shadow PC、paper 目录 + PDF 时使用。
agent_created: true
disable-model-invocation: true
---

# 会议审稿批量起草

## 适用判断

用户是软件安全 / 软件测试 / 程序分析背景，不擅长数学与形式化方法**。审稿时应：

- 对他熟悉的领域（fuzzing、程序分析、漏洞检测、LLM4SE、benchmark/评估方法论、固件与二进制安全）可以给高 Expertise 并做深入技术批评。
- 对不熟悉的领域（理论、密码学等）**诚实降低 Expertise 自评**（1–2），review从简，并在 Comments for PC 里简单说明

## 标准流程

1. **找风格样本**：优先读用户以前手写的审稿。已知位置：
   - 用户提供的 `paper1/review.md` 前例、`paper2/review.md`（结构与语气的最佳样本）
   - 用户提供的 `past_reviews_archive.md`（旧草稿）
   - 如本轮有新会议目录，先看里面有没有已有的 `review.md` / `template.md`。
2. **读表单定义**：每个论文目录里通常有抓取下来的 `hotcrp.md`（含 Title / Abstract / Paper Type / Topics / 全部评分字段）和离线表单 `*-review-*.txt`。**必须用目标会议的字段**，不要套用上一场会议的表单。
   - FC（Financial Cryptography）字段：Overall Merit(1-5) / Paper Influence(1-4) / Method Complexity(1-4) / Reviewer Expertise(1-4) / Paper Summary / Reasons to Accept / Reasons to Reject / Comments for Authors / Comments for PC / Ethics Alarm。
   - ICSE shadow 字段：Overall merit / Reviewer expertise / Novelty / Rigor / Relevance / Verifiability & Transparency / Presentation + Paper summary / Strengths / Weaknesses / Detailed comments / Questions for authors' response / Comments for PC。
3. **抽取正文**：先转 txt 再读，**不要直接 Read PDF**（PDF 会按页带图像，token 开销大 5–10 倍，且 Read 工具会直接拒读二进制）。

   ```bash
   output_dir=$(mktemp -d)
   cd "${REVIEW_DIR:?请设定审稿目录}" || exit 1
   for paper_dir in paper*/; do
     for pdf in "$paper_dir"*.pdf; do
       [ -f "$pdf" ] || continue
       text_file="$output_dir/${paper_dir%/}.txt"
       pdftotext -layout "$pdf" "$text_file" && wc -w "$text_file"
       break
     done
   done
   ```

      分页标记 `===== PAGE n =====` 保留着最有用——写审稿要引用"§IV-B1""Table III"时，能立刻回查原页确认表述。
   **核查数字时不要省这一步**：很多"论文内部矛盾"只有对着原文逐字读才看得出（caption vs 正文、表格列名 vs 全文声称的语言集合）。
4. **评判Novelty/Rigor/Relevance/Verifiability/Presentation**：抓大放小，Novelty要注意搜相关published文章或者arxiv
5. **输出位置与文件名**：按用户指定。输出到`模型名简写.md`

## 审稿结构与语气（照抄这个骨架）

注意写得越多越容易露馅，先凝练high-level大方向特点，若需补充细节得从原文复制。尽量少使用除逗号句号外的其他标点以防AI痕迹。

```markdown
# Review: #<id> <Title>

## Scores
- Overall Merit: **N — <档位原文>**
- ...（其余字段照抄 hotcrp.md 的档位文字，不要自己编）

## Paper summary
简短一段三四句话，主要拼接原文的字句，问题、方法/系统、数据来源与规模、主要结果（带关键数字）。

## Reasons to Accept
+ 不超过五条具体优点，每条只有单个单行凝练短语或短句

## Reasons to Reject
- 不超过五条具体缺点，每条只有单行单个凝练短语或短句
- 注意优缺点数量要跟总体的打分对应。如果要拒的话，就缺点多于优点。如果是borderline，可以相等

## Comments for the authors
如果是顶会，而且比较熟悉的文章，需要按维度分段，每个维度至少一段话，在novelty跟rigor上如果有具体问题的话，可以有多段，其他维度主要是套话除非也有问题。
如果会议比较次要、论文本身比较差或者不熟悉可以不用那个结构，简短直接一点。
写作要简洁凝练多用论文本身字句术语而不是疯狂输出一大堆，可以constructive。

## Questions for the authors' response
1..N，编号，每条应可在 rebuttal 内回答（不要全都要新实验）。

## Comments for PC (hidden from authors)
一般不用写，除非有ethical concern或者是expertise特别低。
```

## 交付后

- 汇总一张表（编号 / 标题 / 各项评分 / 一句话结论）放在回复正文里，便于用户填 HotCRP。
- 询问是否需要把内容回填离线表单 `*-review-*.txt`（格式：`==*== 字段名` 段落下填文本）。
- 不要主动打开/提交 HotCRP；不要替用户最终提交。
