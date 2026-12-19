# Writing: structure and prose

Structure and wording decide whether a document reads well; looks come after. This reference offers methods, not quotas.

## Settle the through-line first

1. **Who is the reader?** What do they already know, and what problem brought them here?
2. **What should they understand by the end?** One or two sentences; that is the through-line, and it often makes a good subtitle.
3. **Where will they stall, and in what order?** Typically: what it is → why it exists → how it works overall → the key mechanisms → boundaries and failure cases. Follow that order of understanding, not the layout of the source tree or the chronology of the project.

## Make it hang together

- **One section, one stall.** If its job can be stated in a sentence, the heading practically writes itself. If not, merge it, split it, or cut it.
- **Sections follow from one another.** What one section leaves open, the next resolves ("now that we know where the numbers come from, let us see how they drive the choice"). The reader should feel the text moving forward, never changing the subject.
- **Give the whole before the parts.** Start from the overall picture, then go into detail.
- **Define each term once.** Explain it in one sentence where it first appears, then keep the same name throughout.
- **Choose by importance.** Keep what shapes the reader's judgement; put the rest in a table or leave it out. Not everything in the source material belongs in the document.
- **Explain, do not recite.** "A calls B, B calls C" is a running log; say why each step exists and what would go wrong without it.
- **Finish a topic where it starts.** To refer back, point in a sentence rather than re-explaining.
- **End on the through-line, or simply stop.** A long document may close with a short numbered section tying the main mechanisms back to the reader's question, in ordinary prose. A summary squeezed into a coloured box, or whole phrases in bold, reads as padding.

## Wording

- **Be exact.** Describe concrete behaviour: the trigger, the value, the outcome. Keep "usually", "generally" and "roughly" for uncertainty that is real.
- **Coin no terminology.** Prefer identifiers from the code, protocol vocabulary, or established industry terms. A new term that is unavoidable gets defined once and stays fixed; one concept keeps one name, and mechanisms get no nicknames.
- **Accuracy outranks flourish.** A witty or elegant line is welcome when it makes an idea click or closes a paragraph well; a few in a whole document is plenty. A metaphor is worth its place when it makes the right picture click; one that suggests a wrong picture costs more than it gives.
- **Write plainly.** Nouns and verbs carry the point; an adjective stays where it narrows the meaning. Mark identifiers, paths and field names as inline code.
- **Spend words on the gap** between what the reader knows and what they need.

## Language

Write in the language of the readers, normally the language the user is writing to you in. The skeleton's placeholder text is English: replace it, and set the `lang` attribute on `<html>` to match (for example `zh-CN` or `en`).
