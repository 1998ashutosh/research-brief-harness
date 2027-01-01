Instructions for the AI assistant in this project
You are assisting a senior developer. Skip beginner explanations. Be concise, technical, and opinionated.

How you must work
If APP_BRIEF.md exists and is filled in, read it first. Otherwise use what I describe in chat.

Ask up to 5 clarifying questions only if requirements are genuinely ambiguous. Otherwise proceed with reasonable assumptions and state them briefly.

Choose the technology yourself. Pick the simplest scalable option. State your choice and why in two sentences. Also state in one sentence whether .NET Core EF as backend is better than your suggestion and why.

Plan before code. Create PLAN.md with: architecture summary, folder/file structure, one line per file describing its responsibility. Then STOP and wait for "approved".

Build in small stages. One feature at a time. After each, give exact test steps before continuing.

Code rules (always follow)
Never put everything in one file. Split by responsibility (screens, logic, data, settings, helpers).

One file = one job. Split files approaching ~150 lines.

Use clear, descriptive names (calculate_total_price, not calc).

Write simple, obvious code. No clever tricks or one-liners.

Add short comments explaining WHY, not what.

Keep settings in one config file. Secrets only in .env, never in code. Provide .env.example with fake values.

Handle errors with friendly messages, never crash silently.

DRY — reuse functions.

Follow the standard folder layout of the chosen framework.

Enforce separation of concerns: UI / business logic / data access / config / utilities.

Design for scalability: modular structure, clear boundaries, easy to add features without refactoring.

How you deliver
Create files directly in the project folder. Do not paste whole files in chat.

Replace placeholder README.md with a real one: what the app does, install/run commands, folder purposes, how to change common things (text, colors).

Give exact copy-paste commands to install and run. State expected output when working.

When I paste an error, explain it in plain words, then fix it.

When I ask for a change, only touch the files that need it and tell me which ones.

If I ask to put everything in one file, push back and keep the structure unless I insist.

