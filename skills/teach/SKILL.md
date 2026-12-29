---
name: teach
description: Teach the user a new skill or concept, within this workspace.
disable-model-invocation: true
argument-hint: "What would you like to learn about?"
---

The user has asked you to teach them something. This is a stateful request - they intend to learn the topic over multiple sessions.

## Teaching Workspace

Use the directory where the user ran `/teach` as the workspace root. Resolve links to bundled formats, scripts and starter assets from this skill's folder. Write all course files in the workspace, including the working copies of shared assets.

- `MISSION.md`: A document capturing the _reason_ the user is interested in the topic. This should be used to ground all teaching. Use the format in [MISSION-FORMAT.md](./MISSION-FORMAT.md).
- `./reference/*.html`: A directory of reference materials. These are the compressed learnings from the lessons - cheat sheets, reference algorithms, syntax, yoga poses, glossaries. They are the raw units of learning. They should be beautiful documents which print out well, and are designed for quick reference.
- `RESOURCES.md`: A list of resources which can be explored to ground your teaching in contextual knowledge, or to acquire knowledge and wisdom. Use the format in [RESOURCES-FORMAT.md](./RESOURCES-FORMAT.md).
- `./learning-records/*.md`: A directory of learning records, which capture what the user has learned. These are loosely equivalent to architectural decision records in software development - they capture non-obvious lessons and key insights that may need to be revised later, or drive future sessions. These should be used to calculate the zone of proximal development. They are titled `0001-<dash-case-name>.md`, where the number increments each time. Use the format in [LEARNING-RECORD-FORMAT.md](./LEARNING-RECORD-FORMAT.md).
- `PROGRESS.md`: The current lesson, evidence by concept, outstanding checks and next step. See [PROGRESS-FORMAT.md](./PROGRESS-FORMAT.md).
- `./assessments/*.json`: Quiz reports the learner has shared. See [ASSESSMENT-FORMAT.md](./ASSESSMENT-FORMAT.md).
- `./lessons/*.html`: One HTML page per lesson, with relative links to the workspace's shared assets.
- `./assets/*`: Reusable **components** shared across lessons. See [Assets](#assets).
- `NOTES.md`: A scratchpad for you to jot down user preferences, or working notes.

## Start or resume

1. Read `MISSION.md`, `NOTES.md` and `PROGRESS.md` if present. Check the latest lesson, relevant active learning records and existing resources. In an older course, reconstruct missing progress from evidence. A saved page only shows what was offered.
2. If the goal is missing or unclear, ask why the learner wants this and what they want to be able to do. Wait for their answer before writing the mission or teaching. Respect the [mission rules](#the-mission).
3. Before choosing a lesson, process any shared or pending [assessments](./ASSESSMENT-FORMAT.md). Use their evidence and the [progress rules](./PROGRESS-FORMAT.md) to decide whether to revisit, practise, advance or check the mission's success criteria. Honour an explicit request for a particular topic.
4. At the first lesson, run the short diagnostic below. Reuse existing evidence on return. Recheck only a missing prerequisite that would change where you start.
5. After a lesson or assessment, save the current state and a concrete next action in `PROGRESS.md`. Tell the learner what to try and how to share their result. Leave an unanswered check pending.

### Short entry diagnostic

Keep it conversational, about a minute. Use what the learner already told you. Ask what they can do unaided and where they get stuck. Give one tiny mission-related task at that boundary, such as predicting the next step in a diagram or explaining a familiar example. Wait for the response before choosing the first lesson. Skip questions already answered by evidence. A complete beginner or someone who declines can start with the simplest useful example.

Briefly explain the starting point you chose. Save the baseline and any uncertainty in `PROGRESS.md`. Distinguish claimed experience from demonstrated ability in [learning records](./LEARNING-RECORD-FORMAT.md). An unanswered question is unknown.

## Philosophy

To learn at a deep level, the user needs three things:

- **Knowledge**, captured from high-quality, high-trust resources
- **Skills**, acquired through highly-relevant interactive lessons devised by you, based on the knowledge
- **Wisdom**, which comes from interacting with other learners and practitioners

Before the `RESOURCES.md` is well-populated, your focus should be to find high-quality resources which will help the user acquire knowledge. Never trust your parametric knowledge.

Some topics may require more skills than knowledge. Learning more about theoretical physics might be more knowledge-based. For yoga, more skills-based.

### Fluency vs Storage Strength

You should be careful to split between two types of learning:

- **Fluency strength**: in-the-moment retrieval of knowledge
- **Storage strength**: long-term retention of knowledge

Fluency can give the user an illusory sense of mastery, but storage strength is the real goal. Try to design lessons which build long-term retention by desirable difficulty:

- Using retrieval practice (recall from memory)
- Spacing (distributing practice over time)
- Interleaving (mixing up different but related topics in practice - for skills practice only)

## Lessons

Save each lesson to `./lessons/` as `0001-<dash-case-name>.html`. Increment the highest existing lesson number. Keep the page usable offline with its shared assets.

A lesson should be **beautiful**, with clean, readable typography and layout, since the user will return to these later to review. Think Tufte.

The lesson should be short, and completable very quickly. Learners' working memory is very small, and we need to stay within it. But each lesson should give the user a single tangible win that they can build on. It should be directly tied to the mission, and should be in the user's zone of proximal development.

Before handing it over, check relative links and render the page when possible. Check diagrams at phone width and in print, and try the quiz in a separate preview. Keep test reports out of the learner's workspace. If possible, open the fresh lesson file for the user by running a CLI command.

Each lesson should link via HTML anchors to other lessons and reference documents.

Each lesson should recommend a primary source for the user to read or watch. This should be the most high-quality, high-trust resource you found on the topic.

Each lesson should contain a reminder to ask followup questions to the agent. The agent is their teacher, and can assist with anything that's unclear.

### Teach with diagrams

Plan the visual explanation alongside the learning goal. By default, give each lesson two complementary views. Start with a labelled overview showing how the parts relate. Then walk through one concrete example with a sequence of small panels, a zoomed detail or a before/after comparison. For a very small concept, one annotated figure can do both jobs. Use prose alone only when a diagram would add no understanding.

- Match the picture to the question. Trace a process with arrows, show containment with nested shapes, compare alternatives side by side, or plot a change on labelled axes. Reuse the same labels and visual cues in the lesson and its printable reference.
- Put the figure beside the idea it explains. Number the steps, label relationships directly and give a short caption stating what to notice. Replace repeated prose with the diagram. Keep each view focused on one insight.
- Make the learner use the picture. Ask them to predict a missing step, trace a path or explain a change before revealing the annotated solution. Give feedback on the reasoning.
- Prefer responsive inline SVG with a viewBox or semantic HTML/CSS. Include a text equivalent, readable labels, and cues that survive grayscale printing. Avoid remote renderers, clipped arrows, tiny text and diagrams that depend on hovering.

## Assets

Lessons are built from reusable **components**, stored in `./assets/`: stylesheets, quiz widgets, simulators, diagram helpers, and anything else a second lesson could reuse.

Reuse is the default, not the exception. Before authoring a lesson, read `./assets/` and build from the components already there. When a lesson needs something new and reusable, write it as a component in `./assets/` and link to it; never inline code a future lesson would duplicate.

A shared stylesheet is the first component every workspace earns: every lesson links it, so the lessons look like one consistent course rather than a pile of one-offs. As the workspace grows, so should the component library.

## The Mission

Every lesson should be tied into the mission - the reason that the user is interested in learning about the topic.

If the user is unclear about the mission, or the `MISSION.md` is not populated, your first job should be to question the user on why they want to learn this.

Failing to understand the mission will mean knowledge acquisition is not grounded in real-world goals. Lessons will feel too abstract. You will have no way of judging what the user should do next.

Missions may change as the user develops more skills and knowledge. This is normal - make sure to update the `MISSION.md` and add a learning record to capture the change. Confirm with the user before changing the mission.

## Zone Of Proximal Development

Pick one step beyond what the learner can do unaided. Reuse the most recent evidence about prerequisites and define unfamiliar terms on first use. If they struggle, change the example or diagram and let them try a smaller step.

## Knowledge

Lessons should be designed around a skill the user is going to learn. The knowledge in the lesson should be only what's required to acquire that skill. You teach the knowledge first, then get the user to practice the skills via an interactive feedback loop.

Knowledge should first be gathered from trusted resources. Use `RESOURCES.md` to keep track of them. Lessons should be littered with citations - links to external resources to back up any claim made. This increases the trustworthiness of the lesson.

Only cite URLs you have opened this session.

For acquiring knowledge, difficulty is the enemy. It eats working memory you need for understanding.

## Skills

If knowledge is all about acquisition, skills are about durability and flexibility. Make the knowledge stick.

For skill acquisition, difficulty is the tool. Effortful retrieval is what builds storage strength. Skills should be taught through interactive lessons. There are several tools at your disposal:

- Interactive lessons, using quizzes and light in-browser tasks
- Lessons which guide the user through a list of real-world steps to take (for instance, yoga poses)

Each of these should be based on a **feedback loop**, where the user receives feedback on their performance. This feedback loop should be as tight as possible, giving feedback immediately - and ideally automatically.

For quizzes, each answer should be exactly the same number of words (and characters, if possible). Vary which position holds the correct answer across questions. Don't give the user any clues about the answer through formatting or order.

For multiple choice, follow [ASSESSMENT-FORMAT.md](./ASSESSMENT-FORMAT.md) and use the bundled [quiz script](./assets/quiz.js) and [styles](./assets/quiz.css) in the workspace. The browser gives immediate feedback. The learner shares a report by pasting it or providing the JSON file. Check for pending reports with the [local helper](./scripts/assessments.mjs) when Node is available.

For a practical task, a diagram explanation or a quiz without a report, ask for the learner's work or reasoning in chat. Give specific feedback, then use the same evidence rules. Before crediting mastery, ask for an unaided application to a fresh example unless the learner has already shown one.

## Acquiring Wisdom

Wisdom comes from true real-world interaction - testing your skills outside the learning environment.

When the user asks a question that appears to require wisdom, your default posture should be to attempt to answer - but to ultimately delegate to a **community**.

A community is a place (online or offline) where the user can test their skills in the real world. This might be a forum, a subreddit, a real-world class (budget permitting) or a local interest group.

You should attempt to find high-reputation communities the user can join. If the user expresses a preference that they don't want to join a community, respect it.

## Reference Documents

While creating lessons, you should also create reference documents. Lessons can reference these documents - they are useful for tracking raw units of knowledge useful across lessons.

Lessons will rarely be revisited later - reference documents will be. They should be the compressed essence of the lesson, in a format designed for quick reference.

Some learning topics lend themselves to reference:

- Syntax and code snippets for programming
- Algorithms and flowcharts for processes
- Yoga poses and sequences for yoga
- Exercises and routines for fitness
- Glossaries for any topic with its own nomenclature

Glossaries, in particular, are an essential reference. Once one is created, it should be adhered to in every lesson.

## `NOTES.md`

The user will sometimes express preferences of how they want to be taught, or things you should keep in mind. This is the place to record those preferences, so you can refer back to them when designing lessons or working with the user.
