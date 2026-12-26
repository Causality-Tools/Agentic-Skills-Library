# Who found what

Read this when somebody asks why, or before changing a rule in this skill. Every page was opened on 26 December 2026, and
each quotation was matched with its words. Most are companies on their own work, or one study: good reasons to
try something and measure it, not proof that it will work here.

| | Source | What it says | How far to trust it |
|---|---|---|---|
| A | [Meta, predictive test selection](https://engineering.fb.com/2018/11/21/developer-tools/predictive-test-selection/), 2018 | Caught over 99.9% of regressions "while running just a third of all tests that transitively depend on modified code" | Their own figures, from a trained model and a vast history. A small project gets the idea, not the number |
| B | [Google, continuous testing](https://research.google/pubs/taming-google-scale-continuous-testing/), 2017 | "very few of our tests ever fail, but those that do are generally "closer" to the code they test" | Large study of one company |
| C | [The value of agent-generated tests](https://arxiv.org/html/2602.07900v2), 2026 | Changing how many tests agents write did "not significantly change final outcomes". Asking two models for fewer cut what they read by 33% and 49% | Small fixes to existing projects, which already had tests. Those two solved slightly fewer (1.8% and 2.6%), within chance. It does not say that a new product needs no tests |
| D | [How much do coding agents over-edit?](https://arxiv.org/abs/2611.34875), 2026 | Agents' changes are larger than developers', and on one benchmark 61% of the extra was tests. Their product code was about as necessary as people's | Not yet peer reviewed |
| E | [Google, mutation testing at scale](https://arxiv.org/abs/2102.11378), 2021 | Breaks only changed lines, once a line. At first developers called 85% of the breaks they were shown unproductive | Strong: years of use |
| F | [Claude Code, best practices](https://code.claude.com/docs/en/best-practices) | A reviewer asked for problems always finds some. Fix them all and "you end up with extra abstraction layers and tests for cases that can't happen". A written rule is usually followed. A hook always runs | The maker's advice |
| G | Cursor, [self-driving codebases](https://cursor.com/blog/self-driving-codebases) and [scaling agents](https://cursor.com/blog/scaling-agents), 2026 | "When we required 100% correctness before every single commit, it caused major serialization and slowdowns". With locks, 20 agents did the work of 1 to 3 | Their own account, of hundreds of agents, and they accepted a small, steady rate of errors. A product that can hurt somebody should not |
| H | [Computational resources and flaky tests](https://arxiv.org/abs/2310.12132), 2023 | 46.5% of the unreliable tests studied depended on what the computer had to spare | 52 open projects in three languages |
| I | [Delete Cargo Integration Tests](https://matklad.github.io/2021/02/27/delete-cargo-integration-tests.html), 2021 | One test program in place of many: Cargo's own tests compiled 3 times faster | One engineer's measurements |
| J | [Claude Code, model configuration](https://code.claude.com/docs/en/model-config) and [effort](https://claude.com/blog/claude-model-and-effort-level-in-claude-code) | Effort also sets how much Claude reads and verifies. Defaults differ by model: look yours up | The maker's guidance, with no times given |
| K | [Anthropic, a C compiler built by parallel Claudes](https://www.anthropic.com/engineering/building-c-compiler), 2026 | "Claude can't tell time and, left alone, will happily spend hours running tests instead of making progress". Its fast check ran a 1% or 10% sample. Checks print a few lines, and log the rest. On one shared problem, 16 agents were no better than one | One project. It also says that the tests must be "nearly perfect", and that new features often broke old ones until the checks became stricter |
| L | [Do context files help?](https://arxiv.org/html/2602.11988) and [do agents obey them?](https://arxiv.org/abs/2611.13709), 2026 | Files of project rules led to more testing and exploring, and over 20% more cost, with no general gain. Some instructions are followed far less than others | Small benchmarks, and short tasks |
| M | [DORA, working in small batches](https://dora.dev/capabilities/working-in-small-batches/) | Small batches are "a safety net for AI adoption", which otherwise tends to make delivery less stable | Large yearly surveys. They show what goes together, not what causes what |
| N | [DORA, guide to its metrics](https://dora.dev/guides/dora-metrics/) | Warns against making a metric the goal, because teams then "game the metrics", and against trusting one metric alone. It measures speed and stability together | Long experience of many companies. It is why pace sits beside faults here, and why only the owner moves the goal |

Also used: [Software Engineering at Google, chapter 11](https://abseil.io/resources/swe-book/html/ch11.html): "The slower a
test suite, the less frequently it will be run, and the less benefit it provides", and tests lose their value as about 1% of
runs fail for no reason.

## Where they disagree

- **Fewer tests or better ones?** C says that the number hardly mattered. K says that the checks decide everything. Both
  can be true: what counts is a check that notices the wrong result, not how many there are.
- **Perfect commits?** G let small errors through for speed. K had to become stricter when old features kept breaking. The
  small check and a full one every five stories sit between the two. Move the five if the figures say so.

## Not found

No study here timed one Claude on one person's computer, compared five stories between full checks with any other number, or
measured a processor limit of five in eight. Nor is there a source for twenty stories in the forecast, or two slips before
stopping. All are starting points, and the Velocity page is there to test them.
