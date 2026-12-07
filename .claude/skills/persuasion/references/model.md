# How A Language Model Writes For Strangers

What helps a chat model write a post or a page for strangers, why its first draft comes out the way it does, how readers respond to text they think is generated, and what practiced readers notice in a finished draft. Measured on the chat models of 2023 to 2026.

## What Helps

- **Asking for several different versions.** Asking a model for five candidates, and for the probability it gives each, gave 1.6 to 2.1 times the variety of a direct request for a poem, a story or a joke (Zhang 2025).
- **Writing many drafts and choosing one.** When each reply was picked from 12 to 20 drafts by a model trained on outcomes, a small model persuaded as well as a far larger one (Hackenburg 2025). In the study where a model's comments changed minds more often than people's, each comment was chosen from 16 candidates by a tournament of model judges, and a person screened it (University of Zurich 2025, unpublished). Picking the best of 20 drafts with a classifier cut a detector's hits by 5 to 10 points (Pagan 2025).
- **A person at the start or the end.** When one person did the planning step, what followed was nearly twice as varied (Li 2026). A person's draft with a model's feedback beat a model's draft (Chen and Chan 2024). Experts ranked a writer's edit of a model's text first two times in three. A model's edit, prompted with 25 examples of professional writers' edits, ranked between that and the unedited draft (Chakrabarty, Laban and Wu 2025).
- **Cutting.** Readers rated posts shortened by 10 to 20% above the originals (Gligorić 2019). Length that carries information still helped: of two versions of one post, the one with more content words was shared more (Tan 2014).
- **More facts, when the reader stays to read them.** In one-to-one conversations with a reader who stays, the more facts a model's argument carried, the more it persuaded (Hackenburg 2025).
- **The cost of optimizing for persuasion.** The most persuasive setup made inaccurate claims 30% of the time, against 16% on average (Hackenburg 2025), and a model tuned on what a simulated audience preferred made more false claims (El and Zou 2025).

## Why A Model Writes The Way It Does

What the people who rated a chat model's answers preferred, and what that did to its text.

- **Length.** Choosing the longer answer agrees with 56% of people's preference labels and 60% of a forum's votes. Training on such labels made outputs 1.3 to 2.3 times longer (Singhal 2024).
- **Tone and agreement.** A very positive answer beat a neutral one 64% of the time in head-to-head votes (LMArena's data, 2025), and models learned to side with the person asking (Sharma 2023).
- **The typical phrase.** Raters preferred it, and training on their preferences narrows the variety an untuned model has (Zhang 2025). Separate runs of one model return the same few ideas (Xu 2025), and stories written with a model's ideas were more alike (Doshi and Hauser 2024).
- **Distance from how people write.** A chat-tuned model is easier to tell from a person than the base model it was tuned from, and a larger model is no closer (Reinhart 2025; Pagan 2025).

## What Training Changes

- **Training on the author's own text.** Fine-tuning on an author's complete works took a detector program's flags from 97% to 3% and reversed experts' preference (Chakrabarty, Ginsburg and Dhillon 2025).
- **Training on what readers did.** A model trained by reward on which ad texts were clicked got 6.7% more clicks than the same model trained to imitate approved copy (Jiang 2025, Meta's own study). Its authors explain the gain by the change of target, from copy a person approved to copy strangers acted on. No study isolates that explanation.
- **Imitating winners added nothing, or did worse.** Fine-tuning a small model on persuasive conversations added nothing measurable, where choosing among its drafts did (Hackenburg 2025). A model fine-tuned on past winning comments changed minds half as often as the prompted ones (University of Zurich 2025, unpublished).

## What Did Not Help

- **Telling the model not to sound like AI.** Posts refined under that instruction were flagged as generated no less often than posts refined under a plain request: 45% against 39% (Joos 2026).
- **A humanizer.** It got past some detector programs, and the majority vote of five practiced readers still caught every humanized article (Russell 2025).
- **A persona, or a description of the audience.** The effect was negligible (Pagan 2025).
- **Examples of good writing in the prompt.** With twenty excerpts of an author in the prompt, a detector program still flagged 97% of the outputs (Chakrabarty, Ginsburg and Dhillon 2025). Examples of winning headlines moved a model's picks from 38% right to 40%, where chance was 33% (Ye 2025).

## How Readers Respond To Generated Text

- **People who often write with chat models can tell generated text, and people who do not use them cannot.** The majority vote of five such people was wrong on one article in 300. One by one they caught 59 to 97% of the generated articles. Four people who do not write with the models flagged generated articles and people's articles about equally often (Russell 2025). Ordinary readers could not tell a model's short post from a person's (Spitale 2023), or a post a model had refined from its original (Joos 2026).
- **Readers respond worse to text they believe is generated.** Saying that a picture ad was made by AI cut its clicks by 31.5% (Ghose 2025, a working paper), and an emotional message believed to be written by AI lowered loyalty and word of mouth (Kirk and Givi 2025).
- **What those five readers went by**, as a share of their explanations, whichever way they judged: vocabulary 53%, sentence structure 36%, grammar and punctuation 25%, originality 24%, and clarity 20%, which covers explaining more than the reader needed (Russell 2025).

## What Practiced Readers Notice In A Finished Draft

This list is for checking a draft once it is written. Practiced readers and Wikipedia's editors point to these patterns. Nobody has counted how often people write them too.

- a contrast that says nothing ("it's not X, it's Y", where deleting the X half loses nothing), a row of fragments ("No X. No Y. Just Z."), a list of three, a last line that sums up or sounds like a saying, a colon before a reveal, staged candor ("and honestly?")
- the words in fashion with models: in late 2026 "quietly", "matters", "steady", "practical", "load-bearing", "doing heavy lifting", and in developer text "spine", "lane", "seam", "gate"
- every sentence about 8 to 20 words long, with nothing but commas and periods
- a reply that restates the post and adds a question

Contractions and "I" are not signs, and writing in lowercase hides nothing. The patterns change with each model release, and Wikipedia's "Signs of AI writing" keeps track of them.
