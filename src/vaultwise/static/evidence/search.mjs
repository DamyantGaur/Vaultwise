const STOP_WORDS = new Set((
  "a an and are as at be by can do does for from has have how i if in is it its me my of on or our " +
  "that the their them there these they this to us was we what when where which who will with would you your"
).split(" "));

function tokens(text) {
  const words = text.toLowerCase().match(/[a-z0-9]+/g) ?? [];
  return words.filter(word => !STOP_WORDS.has(word)).map(word => {
    if (word.length > 4 && word.endsWith("s") && !word.endsWith("ss")) return word.slice(0, -1);
    return word;
  });
}

export function createSearch(corpus) {
  const sections = corpus.flatMap(policy => policy.sections.map(section => ({
    ...section, id: policy.id, title: policy.title,
    headings: new Set(tokens(section.heading)),
    terms: new Set(tokens(`${policy.title} ${section.heading} ${section.text}`)),
  })));
  const frequency = new Map();
  for (const section of sections) {
    for (const term of section.terms) frequency.set(term, (frequency.get(term) ?? 0) + 1);
  }

  return (question, policyId = "", limit = 4) => {
    const query = [...new Set(tokens(question))];
    return sections
      .filter(section => !policyId || section.id === policyId)
      .map(section => {
        const matched = query.filter(term => section.terms.has(term));
        const score = matched.reduce((sum, term) => {
          const weight = Math.log((sections.length + 1) / (frequency.get(term) + 1)) + 1;
          return sum + weight * (section.headings.has(term) ? 1.65 : 1);
        }, 0);
        return {id: section.id, title: section.title, heading: section.heading, text: section.text, matched, score};
      })
      .filter(hit => hit.score > 0)
      .sort((a, b) => b.score - a.score)
      .slice(0, limit);
  };
}
