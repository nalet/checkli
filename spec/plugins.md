# 8 Hygiene, plugins and adapters

## 8.1 Hygiene

A public repository holds no mail address (but a code host's no-reply
address and the example domains), no private key and no token, and none of
the names in a private list kept outside it. The list's file is named by
`CHECKLI_NAMES_FILE`: one rule a line, its name, a tab, a regular expression.
A problem says the file, the line and the rule, never the text it found: a
list of what to look for is itself a description of what it guards.

## 8.2 Plugins and adapters

A plugin is a command that prints one JSON object a line (`file, line, code,
message, level`); Checkli runs it and counts what it prints as problems. Two
come with it: one compares the words a screen shows with the chapter's Words
section, with Vale; one checks deploy configuration against policies, with
Conftest. An adapter keeps each change and its story on the code host in step.

## 8.3 Changes

| No. | Change | Where | Today | Target | Status |
|---|---|---|---|---|---|
| 8.C1 | Hygiene | CLI, CI | zaentrum's neutrality check, and a private names check run by hand | section 8.1, on every file git tracks | built |
| 8.C2 | The plugin contract | CLI | nothing | section 8.2's first sentence | approved |
| 8.C3 | Words | CLI | nothing | the Vale plugin | approved |
| 8.C4 | Policies | CLI | nothing | the Conftest plugin | approved |
| 8.C5 | Issues on GitHub | CLI | zaentrum's stories are filed by scripts of their own | each change and its story in step: the story's title carries the number, its state follows the status | approved |
