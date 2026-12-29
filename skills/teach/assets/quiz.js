// One quiz per lesson. All answers use the original, zero-based choice index.
(() => {
  const root = document.getElementById("teach-quiz");
  const zh = document.documentElement.lang.toLowerCase().startsWith("zh");
  const t = (english, chinese) => zh ? chinese : english;
  const element = (tag, text) => {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    return node;
  };
  const button = (label, action) => {
    const node = element("button", label);
    node.type = "button";
    node.addEventListener("click", action);
    return node;
  };

  function shuffle(question) {
    const order = question.choices.map((_, index) => index);
    for (let i = order.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [order[i], order[j]] = [order[j], order[i]];
    }
    return order;
  }

  function start({ lesson, revision, questions }) {
    const ids = new Set();
    if (!/^\d{4,}-[\p{L}\p{N}]+(?:-[\p{L}\p{N}]+)*$/u.test(lesson)
      || !Number.isInteger(revision) || revision < 1 || !questions.length) {
      throw Error("Check the lesson ID, revision and questions");
    }
    for (const q of questions) {
      if (!q.id || ids.has(q.id) || !q.concept || !q.prompt || !q.hint
        || !Number.isInteger(q.answer) || !q.choices[q.answer] || q.choices.length < 2
        || q.choices.some(c => !c.text || !c.feedback)) {
        throw Error("Invalid quiz question: " + q.id);
      }
      ids.add(q.id);
    }
    const orders = questions.map(shuffle);
    // Even a short quiz should give practice in more than one answer position.
    const slot = orders[0].indexOf(questions[0].answer);
    if (orders.length > 1 && orders.every((order, i) => order[slot] === questions[i].answer)) {
      const order = orders[Math.floor(Math.random() * orders.length)];
      const other = (slot + 1 + Math.floor(Math.random() * (order.length - 1))) % order.length;
      [order[slot], order[other]] = [order[other], order[slot]];
    }

    const started = Date.now();
    const results = questions.map(({ id, concept }) => ({
      id, concept, answers: [], hintsUsed: 0, correct: false,
    }));
    let remaining = questions.length;
    root.replaceChildren();
    questions.forEach((q, i) => {
      const result = results[i];
      const card = element("fieldset");
      card.append(element("legend", (i + 1) + ". " + q.prompt));
      const feedback = element("p");
      feedback.setAttribute("role", "status");
      const choices = element("div");
      const hint = button(t("Hint", "提示"), () => {
        result.hintsUsed = 1;
        hint.disabled = true;
        feedback.textContent = q.hint;
      });
      const reveal = button(t("Show answer", "查看答案"), () => finish(false));

      function finish(correct) {
        result.correct = correct;
        card.disabled = true;
        const key = q.choices[q.answer];
        feedback.textContent = (correct ? t("Correct. ", "答对了。") : t("Answer: ", "答案："))
          + key.text + " · " + key.feedback;
        card.dataset.result = correct ? "correct" : "revealed";
        if (--remaining === 0) {
          const attemptId = Array.from(crypto.getRandomValues(new Uint8Array(16)),
            byte => byte.toString(16).padStart(2, "0")).join("");
          showReport({
            version: 1, lesson, revision, attemptId,
            completedAt: new Date().toISOString(),
            durationSeconds: Math.max(0, Math.round((Date.now() - started) / 1000)),
            questions: results,
          });
        }
      }

      for (const index of orders[i]) {
        const choice = q.choices[index];
        const option = button(choice.text, () => {
          result.answers.push(index);
          option.disabled = true;
          if (index === q.answer) return finish(true);
          feedback.textContent = choice.feedback + t(" Try again.", " 再试一次。");
        });
        choices.append(option);
      }
      card.append(choices, hint, reveal, feedback);
      root.append(card);
    });
  }

  function showReport(report) {
    const { questions, durationSeconds, lesson, attemptId } = report;
    const first = q => q.correct && q.answers.length === 1 && !q.hintsUsed;
    const total = questions.length;
    const count = questions.filter(q => q.correct).length;
    const independent = questions.filter(first).length;
    const hints = questions.reduce((sum, q) => sum + q.hintsUsed, 0);
    const panel = element("section");
    panel.setAttribute("aria-live", "polite");
    panel.append(element("h3", t("Your results", "测验结果")));
    panel.append(element("p", [
      t("Correct", "最终答对") + " " + count + "/" + total,
      t("Unaided first try", "独立首答正确") + " " + independent + "/" + total,
      t("Hints", "提示次数") + " " + hints,
      durationSeconds + t(" s", " 秒"),
    ].join(" · ")));
    const list = element("ol");
    for (const q of questions) {
      const outcome = !q.correct ? t("Answer shown", "已查看答案")
        : first(q) ? t("Unaided", "独立答对") : t("Hint or retry", "提示或重试后答对");
      list.append(element("li", q.concept + " · " + outcome));
    }
    panel.append(list, element("p", t(
      "Paste the report into chat or share the downloaded file. Nothing is sent automatically.",
      "把报告粘贴到对话中，或分享下载的文件。结果不会自动发送。"
    )));
    const json = JSON.stringify(report, null, 2);
    const message = element("p");
    const copy = button(t("Copy report", "复制学习报告"), async () => {
      try {
        await navigator.clipboard.writeText(json);
        message.textContent = t("Copied. Paste it into chat.", "已复制，请粘贴到对话中。");
      } catch {
        message.textContent = t("Copy this text manually.", "请手动复制下方内容。");
        const text = element("textarea");
        text.readOnly = true;
        text.value = json;
        text.setAttribute("aria-label", t("Quiz report", "测验报告"));
        message.append(text);
        text.select();
      }
    });
    const download = button(t("Download JSON", "下载学习报告"), () => {
      const link = element("a");
      const url = URL.createObjectURL(new Blob([json], { type: "application/json" }));
      link.href = url;
      link.download = lesson + "-" + attemptId + ".json";
      document.body.append(link);
      link.click();
      link.remove();
      setTimeout(() => URL.revokeObjectURL(url), 30000);
    });
    panel.append(copy, download, message);
    root.append(panel);
  }

  try {
    start(JSON.parse(document.getElementById("teach-quiz-data").textContent));
  } catch (error) {
    root.textContent = t("Quiz unavailable. Check the lesson data.", "测验无法加载，请检查课程数据。");
    throw error;
  }
})();
