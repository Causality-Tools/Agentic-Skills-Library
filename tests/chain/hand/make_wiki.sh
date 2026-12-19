#!/bin/sh
# A plain folder that stands in for a GitHub wiki clone: a landing page, a sidebar and two pages to copy from.
W="$1"; mkdir -p "$W/images/Method-Notes"
printf '# Home\n\nPages of the test wiki. See [Reports](Reports) and [Method notes](Method-Notes).\n' > "$W/Home.md"
printf '%s\n' '- [Home](Home)' '- [Reports](Reports)' '- [Method notes](Method-Notes)' > "$W/_Sidebar.md"
printf '# Reports\n\n**Status:** current\n\nDated reports, newest first.\n' > "$W/Reports.md"
printf '# Method notes\n\n**Status:** current\n\nHow the figures are made.\n\n![A plain square used as a sample figure](images/Method-Notes/sample.svg)\n' > "$W/Method-Notes.md"
printf '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10" width="10" height="10"><title>Sample</title><rect width="10" height="10" fill="#999"/></svg>\n' > "$W/images/Method-Notes/sample.svg"
