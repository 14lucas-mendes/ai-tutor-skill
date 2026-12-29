# Media Workflow

Leia `references/learning-strategies.md` antes de combinar representações no mesmo objetivo.

Read `references/output-contract.md` and `references/media-providers.md`. This workflow is for artifacts made for later review; a visual requested to understand something during a lesson follows *Explanation visuals* in `references/output-contract.md` instead.

Choose format from the learning need: cards for recall, quizzes for discrimination, maps for relationships, charts for quantitative comparison, images for concrete visualization, infographics for overview, slides for teaching sequence, audio for screen-free review, and video for visual process.

Apply `representational_complementarity` when combining formats. Mark the primary artifact and at most one complementary artifact with a distinct contribution and rationale; do not generate redundant media.

When the learner chose tutor-made media (made locally instead of by NotebookLM), render a video lesson locally with `scripts/video_lesson.py`, following *Local video lessons* in `references/media-providers.md`. When the learner chose video lessons (`course_policy.video`), each course page's video lesson is made with the page, as `references/workflows/course.md` says, and it already covers the lesson: do not offer another video for it unless the learner asks. Without video lessons, a video is offered when parts of a lesson close, never generated unasked. It never reveals the solution of an open task, and it ends with retrieval questions without answers. For screen-free review, offer with it an audio review made with `scripts/audio_review.py` (*Local audio reviews* in the same reference). The video shows the code; the audio asks for recall. For a lesson that explains an idea or a process, prefer the explainer template (*The explainer template* in the same reference) and get its storyboard approved before writing the script. Otherwise prefer the scene catalog; write a custom scene only for a metaphor the catalog does not draw, and check its frames with `still` before the full render. When the learner prefers a retelling because retrieval already happens in cards, the audio is a narrated summary (`"style": "summary"`, same reference).

Otherwise, create the local learning pack first with `scripts/create_learning_pack.py`. Validate source IDs, prompts, accessibility fields, and `evidence_eligible: false`.

For NotebookLM/Gemini, detect an already authenticated browser and feature availability. Immediately before upload, list exact files and obtain specific consent. Without capability or consent, provide the local pack and manual steps. Never claim an external artifact exists until its URL or downloaded file is observed.

After generation, verify claims against sources and ask for a new autonomous explanation or application.
