// Run from the course root. Only an explicit file or stdin can add a report.
// The tutor records processed IDs after applying the evidence to PROGRESS.md.
import { strict as assert } from "node:assert";
import { existsSync, lstatSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from "node:fs";
import { isDeepStrictEqual } from "node:util";

const read = path => readFileSync(path, "utf8").replace(/^\uFEFF/, "");
const ledger = existsSync("PROGRESS.md") ? read("PROGRESS.md") : "";
const processed = new Set([...ledger.matchAll(/^- ([a-f0-9]{32})\s*$/gm)].map(m => m[1]));
const reports = new Map();
const conflicts = new Set();

function collect(source, incoming) {
  try {
    const report = JSON.parse(read(source === "-" ? 0 : source));
    const id = report.attemptId;
    assert(typeof id === "string" && /^[a-f0-9]{32}$/.test(id), "Invalid attempt ID");
    const existing = reports.get(id);
    if (!existing) reports.set(id, { source, report, incoming });
    else if (!isDeepStrictEqual(existing.report, report)) {
      conflicts.add(id);
      throw Error("Conflicting reports for " + id);
    }
  } catch (error) {
    fail(source, error);
  }
}

function validate(report) {
  const { lesson, revision, completedAt, durationSeconds, questions } = report;
  assert(report.version === 1, "Unknown report version");
  assert(typeof lesson === "string" && /^\d{4,}-[\p{L}\p{N}]+(?:-[\p{L}\p{N}]+)*$/u.test(lesson), "Invalid lesson ID");
  const page = read("lessons/" + lesson + ".html");
  const data = page.match(/<script\b[^>]*\bid=["']teach-quiz-data["'][^>]*>([\s\S]*?)<\/script>/i);
  assert(data, "Quiz data missing from lesson");
  const quiz = JSON.parse(data[1]);
  assert(quiz.lesson === lesson && Number.isInteger(revision) && revision > 0
    && revision === quiz.revision, "Lesson or revision mismatch");
  assert(typeof completedAt === "string" && new Date(completedAt).toISOString() === completedAt
    && Number.isSafeInteger(durationSeconds) && durationSeconds >= 0, "Invalid timing");
  assert(Array.isArray(questions) && questions.length && questions.length === quiz.questions.length,
    "Incomplete quiz");
  const ids = new Set();
  for (const [i, item] of questions.entries()) {
    const q = quiz.questions[i];
    const { id, concept, answers, hintsUsed, correct } = item;
    assert(typeof id === "string" && id && !ids.has(id) && id === q.id
      && typeof concept === "string" && concept && concept === q.concept, "Question mismatch");
    ids.add(id);
    const valid = n => Number.isInteger(n) && n >= 0 && n < q.choices.length;
    assert(Array.isArray(q.choices) && q.choices.length >= 2 && valid(q.answer)
      && Array.isArray(answers) && answers.every(valid) && new Set(answers).size === answers.length
      && !answers.slice(0, -1).includes(q.answer) && correct === (answers.at(-1) === q.answer)
      && (hintsUsed === 0 || hintsUsed === 1), "Invalid answer history for " + id);
  }
}

function fail(source, error) {
  console.error(source + ": " + error.message);
  process.exitCode = 1;
}

if (existsSync("assessments")) {
  assert(lstatSync("assessments").isDirectory(), "Expected a local assessments directory");
  for (const file of readdirSync("assessments", { withFileTypes: true })) {
    if (file.isFile() && file.name.endsWith(".json")) collect("assessments/" + file.name, false);
  }
}
for (const input of process.argv.slice(2)) collect(input, true);

for (const [id, { source, report, incoming }] of reports) {
  if (conflicts.has(id) || processed.has(id)) continue;
  try {
    validate(report);
    let path = source;
    if (incoming) {
      mkdirSync("assessments", { recursive: true });
      path = "assessments/" + report.lesson + "-" + id + ".json";
      writeFileSync(path, JSON.stringify(report, null, 2) + "\n", { flag: "wx" });
    }
    console.log(JSON.stringify({ pending: id, path, completedAt: report.completedAt }));
  } catch (error) {
    fail(source, error);
  }
}
