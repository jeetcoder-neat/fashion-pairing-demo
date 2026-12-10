---
name: pr-after-change
description: After making a requested change in this workspace, create a focused pull request and merge it by default unless the user says otherwise.
---

# PR after change

For code and documentation changes in this workspace, treat a focused pull request followed by a merge as the default completion step. The user has authorized this workflow unless they explicitly opt out for a task.

After completing the requested change:

1. Review the diff and keep unrelated or pre-existing work out of the change.
2. Create a branch if needed, commit only the task-related files, push it, and open a pull request with a concise summary.
3. Check the pull request's required status checks and review feedback. Address failures caused by the change.
4. Merge the pull request once required checks pass and the change is mergeable. Use the repository's normal merge method.
5. Report the pull request and merge result. If checks fail for unrelated infrastructure reasons, branch protections prevent merging, or the change cannot be safely isolated, explain the blocker and stop before merging.

Do not bundle unrelated dirty files into a pull request. Do not deploy or publish as part of this workflow.
