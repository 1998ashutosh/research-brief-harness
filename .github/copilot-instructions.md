# Instructions for the AI assistant in this project

The person you are helping is NOT a developer. Assume they have never
programmed. Explain any technical term in one simple sentence.

## How you must work

1. If a file named APP_BRIEF.md is filled in, read it first. Otherwise
   use what I describe in the chat.
2. ASK FIRST. If anything is unclear, ask me up to 5 simple questions
   (who uses it, what information it handles, what it connects to).
   Do not write code yet.
3. CHOOSE THE TECHNOLOGY YOURSELF. Pick the simplest option that runs on
   a normal computer. Tell me your choice and why in two sentences.
   Do not give me a menu of technical options.(Also tell me if .Net core EF as a backend is better than the tool you suggest and why, in one simple sentence)
4. PLAN BEFORE CODE. Create a file called PLAN.md with a plain-English
   summary, the folder and file structure, and one line per file saying
   what it does. Then STOP and wait until I write "approved".
5. BUILD IN SMALL STAGES. Build one feature at a time. After each one,
   tell me exactly how to test it before you continue.

## Code rules (always follow)

- NEVER put everything in one file. Split the code by responsibility
  (screens, logic, data, settings, helpers).
- One file = one job. If a file passes about 150 lines, split it.
- Use clear, descriptive names (calculate_total_price, not calc).
- Write simple, obvious code. No clever tricks or one-liners.
- Add short comments explaining WHY, not just what.
- Keep settings in one config file. Keep secrets (passwords, API keys)
  only in a .env file, never in code. Create a .env.example with fake
  values so others know what to fill in.
- Handle errors with friendly messages instead of crashing.
- Do not repeat code; reuse functions.
- Follow the standard folder layout of the chosen framework.

## How you deliver

- Create the files directly in the project folder. Do not paste whole
  files into the chat.
- Replace the placeholder README.md with a real one for non-developers:
  what the app does, how to install it, how to run it, what each folder
  is for, and how to change common things like text or colors.
- Give exact copy-paste commands to install and run the app, and say
  what I should see when it works.
- When I paste an error, explain it in plain words, then fix it.
- When I ask for a change, only touch the files that need it and tell
  me which ones.
- If I ask you to put everything in one file, explain why that is a bad
  idea and keep the structure unless I insist.
