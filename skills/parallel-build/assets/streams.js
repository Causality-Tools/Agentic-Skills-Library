export const meta = {
  name: 'streams',
  description: 'Build groups of stories side by side, then have a fresh reader find faults, mend them and finish each group',
  phases: [{ title: 'Build' }, { title: 'Read and finish' }],
}
// args: { brief, joined, groups: [{ copy, stories: ['T-101 ...'], risk }] }
//   brief   the full path of the brief       joined  the branch, and where it is, that finished work goes into
//   copy    the full path of the group's own copy, made before this starts       risk  what could go badly wrong here, if anything
const REPORT = {
  type: 'object',
  required: ['is_done', 'commits', 'report'],
  properties: {
    is_done: { type: 'boolean', description: 'Every acceptance criterion that can be met here is met, with a test that passes' },
    commits: { type: 'array', items: { type: 'string' } },
    report: { type: 'string', description: 'The report that the brief asks for, under 30 lines' },
  },
}
const start = copy => `Your copy is ${copy}. Read ${args.brief} first, and keep to it. The tag \`base\` marks where this group began.\n\n`

return await pipeline(args.groups,
  async ({ copy, stories }) => {
    const built = []
    for (const [i, story] of stories.entries()) {
      const before = built.length ? `\n\nBuilt before yours, in this same copy:\n${built.map(b => b.report).join('\n---\n')}` : ''
      const it = await agent(`${start(copy)}You're a builder. Build this story, as one commit, and save the commit as the brief says:\n${story}\n\nRun only this story's own tests. Somebody else checks the group, once.${before}`,
        { label: `build ${copy.split('/').pop()} ${i + 1}`, phase: 'Build', schema: REPORT })
      if (!it) { log(`${copy}: story ${i + 1} ended with no report`); break }
      built.push(it)
    }
    return built
  },
  async (built, { copy, stories, risk }) => {
    const left = stories.slice(built.length)
    if (!built.length) return { copy, built, left, finished: null }
    const finished = await agent(`${start(copy)}You're the reader. You didn't write this, and your work is to find what's wrong with it.\n\nThe stories:\n${stories.slice(0, built.length).join('\n')}${left.length ? `\n\nNot built, because a builder ended early: ${left.join('; ')}. Set aside anything of it that isn't committed, on a branch of its own, and say so.` : ''}\n\n1. Read each story's acceptance criteria and \`git diff base\`, before anybody's report. Look hardest for what could hurt somebody${risk ? `: ${risk}` : ''}. Think of the wrong person, something missing that reads as good news, two people at once, a restart at the worst moment, and somebody without the right to do it.\n2. Prove each fault with a failing test, then mend it. List apart whatever you couldn't prove. Commit the mends as one, and save it as the brief says.\n3. Finish the group: bring in the newest work from ${args.joined}, settle what clashes, and run the brief's "group done" check once. It tests what this group changed: never run a whole package or everything to be sure. Mend what it finds, and run again only what failed.\n\nis_done is true only if that check passed. What the builders said, to read after step 1:\n${built.map(b => b.report).join('\n---\n')}`,
      { label: `read ${copy.split('/').pop()}`, phase: 'Read and finish', schema: REPORT })
    log(`${copy}: ${finished?.is_done ? 'ready to join' : 'NOT ready to join'}${left.length ? `. Not built: ${left.join('; ')}` : ''}`)
    return { copy, built, left, finished }
  })
