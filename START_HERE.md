# Start here: building an app with Copilot

This project already contains rules for the AI assistant
(`.github/copilot-instructions.md`). You do not need to read or change
them. They make Copilot ask questions first, plan before coding, and
keep the code in small, readable files. They apply to every model you
pick in Copilot.

## Steps

1. Open this folder in VS Code.
2. Fill in `APP_BRIEF.md` in your own words.
3. Open Copilot Chat, switch to **Agent mode**, pick any model, and send:
   "Read APP_BRIEF.md and start with your questions."
4. Answer the questions. Copilot will then write `PLAN.md`.
5. Check the plan (see below). Reply **approved**, or ask for changes.
6. Build one feature at a time and test each one before the next.
7. If something breaks, paste the exact error message and say "fix this".

## Check the plan before you say "approved"

- Can I understand what each file does from its name and one-line description?
- Is the code split into several small files, not one big one?
- Is there a README that explains how to run the app?

If not, reply: "Simplify this plan, rename the files so a non-developer
understands them, and split anything big."

You can also ask: "Explain this plan as if I have never programmed."

## Keep usage costs down

- Start a new chat for each new feature. Long chats cost more.
- Use a lighter model for small changes (text, colors) and a stronger
  one for the plan.
- Describe changes clearly to avoid repeated fixing.

## Before sharing the app with others

If the app uses company data or will be used by more than just you, ask
a developer or IT to review it first. Readable code is not the same as
secure code.
