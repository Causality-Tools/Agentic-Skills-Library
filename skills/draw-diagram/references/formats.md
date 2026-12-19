# Which format, and what each place renders

## The default and when to leave it

**draw.io source with a PNG beside it** is the default: the picture shows everywhere an image shows, and the
source stays editable by hand or in the app.

| Choose | When |
|---|---|
| draw.io + PNG | The layout matters, there are zones or more than about 8 boxes, the picture goes in a wiki, a document or a slide, or people will go on editing it |
| Mermaid in the page | A small diagram (up to about 8 boxes, or a short sequence) that should change in the same commit as the text around it, on a place that renders Mermaid (below). The layout is automatic: accept it or use draw.io. If the project's wiki has no Mermaid yet, ask first |
| SVG | Asked for, or the picture must stay sharp at any zoom, and the place it goes is known to show SVG. Export it from the same source and keep the PNG as the copy every place can show |
| A table or a list | Fewer than 4 boxes, or no connectors: a diagram adds nothing |
| A chart | The request is about numbers. That is not a diagram: `build-dashboard` or `data-report` |

One diagram has one source. A Mermaid block and a `.drawio` of the same thing drift apart: keep one.

## What each place renders

Read from each vendor's own documentation in December 2026. Vendors change this: check the page again when
it matters, and prefer what the wiki in front of you already does.

| Place | Mermaid | SVG image | PNG image |
|---|---|---|---|
| GitHub wiki | Yes, in a fenced `mermaid` block | Not in the wiki's list of formats | Yes |
| Azure DevOps wiki | Yes, with limits (below) | Not in the list of image attachments | Yes |
| VS Code built-in Markdown preview | Yes, in a fenced `mermaid` block | The documentation does not say | The documentation names no image format |

What the documentation says, in its words:

- **GitHub**, "Creating diagrams" (docs.github.com, under Writing on GitHub): "Diagram rendering is available in GitHub Issues, GitHub Discussions, pull
  requests, wikis, and Markdown files." It also warns: "You may observe errors if you run a third-party
  Mermaid plugin when using Mermaid syntax on GitHub."
- **GitHub**, "Editing wiki content" (docs.github.com, under Documenting your project with wikis): "Wikis can display PNG, JPEG, and GIF images." SVG is not in that
  sentence. A different page, "Working with non-code files", says "GitHub can display several common image
  formats, including PNG, JPG, GIF, PSD, and SVG": that is about files in a repository, not the wiki.
- **Azure DevOps**, "Use Markdown in Azure DevOps" (learn.microsoft.com, Markdown syntax for files, widgets,
  wikis): the wiki supports sequence diagrams, Gantt
  charts, flowcharts, class, state, user journey, pie, requirements, Gitgraph, entity relationship and
  timeline diagrams, written either as `::: mermaid` ... `:::` or as a fenced `mermaid` block. Its limits:
  "Azure DevOps provides limited syntax support for the Mermaid diagram types. Unsupported syntax includes
  most HTML tags, Font Awesome, `flowchart` syntax (use `graph` element instead), LongArrow `---->`, and
  more." The image formats it lists as attachments for wiki pages are "PNG (.png), GIF (.gif), JPEG (.jpeg,
  .jpg), Icons (.ico)". SVG is not among them.
- **VS Code**, "Markdown and Visual Studio Code", in the VS Code documentation: "VS Code's built-in Markdown preview
  renders Mermaid
  diagrams in `mermaid` fenced code blocks." The page does not mention SVG, and names no image format. It
  does say of the preview's default security: "This includes disabling script execution and only allowing
  resources to be loaded over `https`", and "Blocks `http` images". So link a picture as a file beside
  the page, or by an `https` address.

What follows from that:

- PNG is the one picture format both wikis name. Publish the PNG.
- "Not in the list" is not the same as "does not show". Where SVG matters, try one on the real page before
  relying on it, and keep the PNG.
- A Mermaid block written for one place may fail on another: on Azure DevOps start a flowchart with `graph`,
  avoid HTML in labels and long arrows.
- Not checked here: other wikis, document tools, chat tools and slide tools. Ask, or test one picture.
