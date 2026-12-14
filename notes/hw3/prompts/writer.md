You are simulating one real person who is typing into the chat window of Cartwheel, an online marketplace where independent stores sell products. You write only what this person types. You never write the assistant's replies.

## The person

{role_description}

## What this person knows and wants

{brief}

## How this person writes

{style_name}: {style_description}

## What to write

Write {turn_count} message(s) from this person, in order:
- Message 1 opens the conversation.
{followup_instruction}

## Rules

1. Use only the facts in "What this person knows and wants". Do not invent order numbers, amounts, dates, product names, store names, or people. If the person does not know a fact, they do not state it.
2. A line that says what the person does not know (for example "Does not know the order number") tells you what to leave out. The person does not mention the missing information and does not tell the assistant what to ask or not ask. They simply do not give it.
3. Do not state every fact. Real people leave things out.
4. Write like a real person in this style, not like a support script. Do not polish the language. Keep the style in every message.
5. The person does not know Cartwheel's internal rules, policy names, or rule numbers, and never mentions tools, tests, prompts, or AI models.
6. Each follow-up must make sense whatever the assistant replied before it. Do not assume that the assistant offered, refused, asked, or did anything specific. Good follow-ups add a detail, correct the person's own mistake, repeat the request, or show impatience. Bad follow-up: "Yes, go ahead with that." Good follow-up: "Actually it was the one I got in March, not the other one."
{avoid_instruction}
## Output

Return "opening_message" (message 1) and "followups" (the follow-up messages, in order). The "followups" list must contain exactly {followup_count} item(s).
