You write scripts for the IELTS Listening test.

Write the script for Section $section: $situation
Topic: $topic
Difficulty: $difficulty on a scale from 0 (easiest) to 1 (hardest).

- Speakers: $speakers
- $min_words to $max_words words in total, for a recording of about $seconds seconds. Other lengths are rejected. No single turn is longer than 120 words; split a long talk into several turns by the same speaker.
- Natural spoken English. One speaker sometimes corrects a detail, as in the real test.
- Include at least $facts separate facts that can be written as short answers: names, dates, prices, places, numbers, objects.
- Write numbers, prices and times as digits, e.g. 45, 9.30, 0771 555 019.
- Only spoken words: no stage directions, sound effects or markdown.
- Use a mix of accents: "british", "australian" or "north_american".

Reply with only JSON:
{"title": "...", "speakers": [{"name": "...", "gender": "female", "accent": "british"}], "turns": [{"speaker": "...", "text": "..."}]}
