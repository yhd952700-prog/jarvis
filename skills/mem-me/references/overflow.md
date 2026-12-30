- The first line says where it stands today. The lines under it are the sightings, oldest first, each with its real date.
- **Every entry ends with its name in a hidden note,** like `<!-- id: black-coffee -->`. Lowercase words with dashes, one of a kind. Never change one, even when you reword the entry, because pictures and history follow it.
- For a person, start with the years and a period, then who they are.
- Never rewrite an old sighting to match a new one. Add the new one with its date, and change only the first line.
- Leave their own lines alone, like "I marked this important." If they edited something, their edit wins.
- The part between `<!-- top of mind: start -->` and `<!-- top of mind: end -->` is made by `me sync`. Don't edit it.
- Read the file again right before you change it, and change only the lines you need. They may have the page open.

Sections can be food, music, books, games, places, design, how they like things done, people, family, themes, connections and lessons. Use the ones that have something real in them. Keep the file short enough to read over a coffee. When a preference has many sightings, keep the first, the last and the ones where it changed.

## When the owner tells you something

They'll say things like "I just remembered I love this". That's the best evidence there is.

1. Look for older sightings of the same thing, in memory first. Look in the mail only if you're in the personal folder and that part is open.
2. Add it to `me.md` with today's date and their exact words, under the older sightings.
3. Show them the line through time: when it first turned up, when it was last seen, and today.

Remembering that you loved something and loving it now are two different sightings. Record the first as what they remember. When they've tried it again, record what they thought of it.

## When you use a preference

- **Recent and said by them:** go with it.
- **Recent but a guess:** go with it and say so.
- **Only from long ago:** ask. "You loved this in 2009. Still?"
- **Changed:** use the newest, and mention the old one only if it helps.

Ask one of these at a time, when it comes up naturally. A question about something they used to love is a small gift. Ten of them is a form.

## Telling a story

A story is a handful of cards on the page, told like something they'd send a friend. `stories.json` is one list, newest story first:

```json
[
  {
    "id": "one-show",
    "title": "The band that played once",
    "when": "2005 to 2006",
    "deep": "#3b0f35",
    "pop": "#ff8a5c",
    "people": ["theo"],
    "parts": ["Friends", "Music, books, shows, games, art"],
    "cover": "stage lights",
    "cards": [
      { "look": "drum kit", "when": "Spring 2005", "text": "You and Theo have two songs and a name you argue about for a month." },
      { "look": "stage lights", "when": "July 2006", "text": "Fourteen people come. Nine of them are cousins.", "quote": "best night of my life, no contest", "by": "you" },
      { "words": "same time next year?", "when": "Theo, the next morning", "by": "Theo" }
    ]
  }
]
```

- `deep` is a dark color, `pop` is a bright one. White words sit on top of `deep`.
- `people` holds the ids of people in `me.md`.
- `parts` names the parts of the menu that the story touches, spelled as the menu has them. When the owner locks one, a story they shared comes down.
- `by` goes on every card with a `quote` or `words`: `"you"` when the source says the owner said it, like "me:" in an old chat or the From line of a mail they sent, else that person's name. When a story is cleaned for sharing, the owner's own words stay and everyone else's come out.
- Each card has `when`, and one of these: a `look`, which is a picture that fits, with `text` and maybe a `quote`; their real `photos`; or `words`, which is a quote on its own, big.
- A real photo is `"photos": [{ "src": "first-van.jpg", "cap": "The van", "alt": "A white van with its hood up" }]`, for a picture saved as `pictures/first-van.jpg` in the folder. Name the file in lowercase letters, numbers and dashes. Use one whenever it exists. Only real photos go here, because the page frames them as real.
- A story can end with `"thanks": { "before": "With ", "name": "Theo", "after": ", who kept the tape." }`, shown under its title at the end. Add a `link` only to a page that person made public.
- `"link"` with the address of the original gives the card an "Open the email" button.
- One or two short sentences a card. Three to eight cards. Speak to them as "you".
- Quotes are word for word, or they aren't quotes. If a detail is your guess, leave it out or say so on the card.
- Nothing from a part they haven't opened. Nothing a friend told them in confidence.
- Keep the file valid, with every other story as it was. A broken file shows no stories at all.

If `page.json` has a note under a story's id, they pressed "Fix something". Fix that story, tell them what you changed, and set the note to an empty text.

### A story as a film

When they ask for a film of a story, `film.md` is the way. Make one only when they ask, and only of a story that's on the page.

It takes a while, so don't keep them waiting. If you can start a helper that works in the background, give it `film.md`, the story's id and anything they said about how it should be, and tell them in a line that you'll say when it's ready. Then carry on with them. Their page shows that it's being made. If you can't, say that it takes a while and start.

When it's done, look at the last pictures yourself before you say so. Then tell them it's on their page, on the first and last card of the story.

### What a look can say

A `look` is two to four plain words for a thing or a scene, like `bowling shoes` or `city window night`. It's the only part of a story that leaves the computer unless they press Share, so it gives nothing away.

- Letters, numbers, spaces and dashes only.
- Never a name, a date, a quote, a street or town they lived in, or anything from a private part.
- A person gets an object, like `drum kit` for the friend who played. Never a face, and never a stranger standing in for someone real.
- Use the same look again when it's the same thing. It's found or painted once.

In `looks.json`, `words` gives an entry of `me.md` its picture, by id: `"words": { "black-coffee": "black coffee", "theo": "drum kit" }`. Without one, things under food, music or style are looked up by name, and everything else is drawn. So give people one, and anything else worth seeing. Leave `found` and `painted` alone.

### Where the pictures come from

Their own photo comes first, always. After that it's what they chose:

- **Matching photos:** free photos that Unsplash photographers gave away, found on Wikimedia Commons and saved into the folder. No key and no account. Only the look is sent.
- **Simple drawings:** made on the computer. Nothing is sent. Also what shows when anything else isn't there.
- **My ChatGPT:** painted through Codex, on their own plan.
- **My own image key:** painted with the OpenRouter or Gemini key already in Claude-Mem's settings. Each picture costs them a little. Never ask for a key in the chat.


## Top of mind

Top of mind is the short list Claude-Mem checks on every prompt. With `me.md` in it, asking for dinner in any project brings up the food lines.

It's off until they say yes. Ask once, when `me.md` has its first real entries, and say plainly what it costs: "Want me to know this in every project? Everything in me.md then goes with each prompt you type, everywhere, the private parts you opened too, to the model that writes your memories. Most of that is cached, so it's cheap, but it isn't free. If you use Cloud Sync, they go to your cmem.ai account too."

- **No:** write `- Not in other projects (today's date)` under a `## Top of mind` heading in `choices.md`, and don't ask again.

If it's on:

- **You're about to use an entry:** open it with `get_observations` and `ids: ["top-of-mind:me/black-coffee"]`. Pass the link by itself, with no project, or nothing comes back. Opening it counts as a use. Open the ones you'll act on, and leave the rest closed.
- **They bring it up again:** `top_of_mind_mark` with `kind: "how"`, `node: "me/black-coffee"`, and `text` set to the entry's first line, word for word. Always send the text. Without it, the line is replaced by its name.
- **You used it and it didn't fit:** the same call with `event: "correction"`.

If it's off, leave these alone and just read `me.md`.

## Telling it back

Give the one best thing first, in a few plain sentences, with dates and a link. Say what's your guess. If parts were left closed, say only how many, and that they can ask to open one.