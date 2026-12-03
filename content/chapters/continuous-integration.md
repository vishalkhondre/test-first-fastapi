---
outcome: you’ll run the chapter 9 checks on GitHub, find a failing assertion in the logs and verify the fix on a new commit.
checkpoint: ch-continuous-integration
previous: ch-quality-gates
---

A teammate asks, “Did the tests pass?” You remember seeing 17 passes. Then you remember changing a file before you pushed.

Which version did you test?

In this chapter you’ll push three commits. You’ll use GitHub’s record of each run to tell exactly which version passed, which failed and why.

## Before you start

Allow about 35 minutes, plus any time GitHub spends waiting for a runner. Use [Git 2.23 or later](https://git-scm.com/downloads), Bash and a text editor. On Windows, use WSL 2. You’ll need a GitHub account that can create a repository, push workflow files and run GitHub Actions. For a private repository, check your account’s [Actions usage and billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions) before starting.

Check that `git config user.name` and `git config user.email` print the identity you want on your commits. If either is empty, [configure Git](https://git-scm.com/book/en/v2/Getting-Started-First-Time-Git-Setup). For your first push, follow [GitHub’s Git authentication guide](https://docs.github.com/en/get-started/git-basics/set-up-git#authenticating-with-github-from-git).

You won’t need to start Docker on your computer. GitHub will run Docker on its own machine. If you can’t push from this computer, skip step 1, create the file in step 2 and make the first commit in step 3 without pushing. Then use the [worked runs](#worked-runs) in place of steps 4 and 5. Skip Try it and compare your local files at the checkpoint. This leaves you with the code for chapter 11, but you won’t have verified your own hosted run.

If you finished [chapter 9](quality-gates.md), open your project folder and skip the clone. Otherwise, start where there’s no `flagpost` folder.

```bash
git clone --origin course https://github.com/vishalkhondre/test-first-fastapi-project.git flagpost
cd flagpost
git switch -c learn-ci refs/tags/ch-quality-gates
```

Check your starting point.

```bash
git fetch course --tags
git status --short
git diff --exit-code refs/tags/ch-quality-gates HEAD -- . ':(exclude)README.md' ':(exclude)LICENSE'
git rev-parse --verify refs/tags/ch-continuous-integration
```

The working tree should be clean. The comparison should be quiet apart from a deliberate host port edit. The last command should print a commit starting with `1d5f8fb`. Resolve any unexpected differences before you push.

## Where we are

**Continuous integration**, or CI, means bringing small changes together often and checking that they still work together. We’ll start by checking each branch push. Later, a team can require a passing check before merging a change.

A **workflow** is the set of instructions you give GitHub. A **run** is one execution of those instructions. A **runner** is the machine that does the work.

{{figure ci | A green result belongs to a particular commit. A new push needs its own result.}}

## 1. Give yourself somewhere to push

Open [Create a new repository](https://github.com/new) in your own GitHub account. Name it `flagpost-practice`. Choose **Private** for this exercise. Leave the README, licence and .gitignore options empty so there’s no initial commit to reconcile.

Copy the HTTPS URL from the new repository. In the next block, replace `YOUR-USERNAME` with your GitHub username. If you already use Git over SSH, you can use the SSH URL instead.

Run `git remote -v` first. If `practice` is already listed, verify its push URL and skip the add command. If it points elsewhere, use a different unused remote name throughout the chapter.

```bash
git remote add practice https://github.com/YOUR-USERNAME/flagpost-practice.git
git remote get-url --push practice
```

You now have two names for two different places. `course` is where you fetch checkpoints. `practice` is where you’ll push your work. The push address should point to your own empty repository.

A push shares the commits leading up to the one you send. Use a clean course clone if your current project history contains unrelated work or private settings. Check what’s in the current commit and which branch you’re on.

```bash
git ls-files
git log --oneline
git branch --show-current
```

The first command lists tracked files. The second lists the commits you’re about to share. If Git opens a long list, press `q` to close it. The branch name can be anything. We’ll send its current commit, called `HEAD`, to a branch called `ci-practice` on GitHub. The commands below name the destination every time. They won’t change where you fetch course tags.

## 2. Write the workflow

Create the folder at the root of the project, next to `app` and `tests`.

```bash
mkdir -p .github/workflows
```

Create `.github/workflows/ci.yml`. Use spaces for indentation.

{{file ch-continuous-integration .github/workflows/ci.yml}}

Read the file from the top.

- **When does it run?** `push` with the branch pattern `'**'` matches branch names, including names with slashes. A tag push alone won’t start this workflow. A local commit won’t start it either.
- **What can it do?** `contents: read` lets the job read the repository. Checkout leaves no Git credentials configured for later steps because we set `persist-credentials` to false.
- **Where does it run?** GitHub gives the `check` job a fresh Ubuntu runner. The steps share that machine and its files. The job has a ten-minute limit.
- **Which files does it see?** Checkout brings the pushed revision into the runner’s workspace. Your unsaved edits and untracked files stay on your computer.

The next three steps use commands you already know. Compose builds the image and starts Postgres and the web app. Alembic upgrades `flagpost`. The test fixture builds its own tables in `flagpost_test`. Running the migration separately catches an error that creating tables from the Python models could miss.

The job runs `sh check.sh` inside `web`. The `-T` option lets Compose run without an interactive terminal. If a check fails, the script exits with a nonzero status. That makes the step fail.

:::predict
If pytest fails, will GitHub still run the last step? If that step succeeds, what will the job result be?
:::

`if: always()` tells GitHub to attempt cleanup even after an earlier failure. A successful cleanup doesn’t erase the failed check. You’ll see both results in the same run.

## 3. Push the first commit

```bash
git add .github/workflows/ci.yml
git diff --cached --stat
```

Expect one new file. Commit it and print its ID.

```bash
git commit -m "Run Flagpost checks on every branch push"
git rev-parse --short HEAD
```

If you’re following without a GitHub repository, stop here and skip to the [worked runs](#worked-runs). Otherwise, push your commit.

```bash
git push practice HEAD:refs/heads/ci-practice
```

Keep the short commit ID handy. In your practice repository, open **Actions**, choose **Flagpost checks** and open the run for that commit. Click the `check` job and expand **Run the chapter 9 checks**.

Look for a passing lint check, 14 formatted files, 17 passing tests and coverage above 95%. The first build may take a few minutes. Wait for it to finish before making the next change.

A passing run tells you the committed project builds on a fresh machine. The API tests still call FastAPI inside pytest. This workflow doesn’t send a request over the network to the running web server.

## 4. Make one test fail on purpose

Open `tests/test_health.py`. Change only the expected status from `200` to `201`.

```python
    assert response.status_code == 201
```

The health route reads information. It doesn’t create a resource, so we expect the app to keep returning `200`. Leave the route alone.

```bash
git diff -- tests/test_health.py
git add tests/test_health.py
git commit -m "Exercise: expect the wrong health status"
git rev-parse --short HEAD
git push practice HEAD:refs/heads/ci-practice
```

Open the new run and match its commit ID with the one in your terminal. Expand the failed step. Start at the line beginning with `>` in the pytest output. The last message about an exit code tells you the command failed, but it doesn’t tell you why.

{{output continuous-integration/failure}}

Read `assert 200 == 201` from left to right. The app returned `200`. The test expected `201`. Coverage still reached 98.23%. The code ran, but an assertion failed. Check that **Stop the services** passed even though the job failed.

## 5. Fix the expectation

Change `201` back to `200` in the test. Save the file.

:::predict
You’ve saved the fix locally. If you click **Re-run jobs** on the failed run, will GitHub see it?
:::

A re-run uses the earlier commit. To check your fix, send a new one.

```bash
git diff -- tests/test_health.py
git add tests/test_health.py
git commit -m "Restore the health status and verify the fix"
git rev-parse --short HEAD
git push practice HEAD:refs/heads/ci-practice
```

Wait for the new run to finish. You should now have three results. The middle one is still red. That’s useful history. You can open it later and see what the test caught.

## Worked runs

These runs used the course project. Your commit IDs and timings will differ.

| Commit | Change | Result |
| --- | --- | --- |
| [1d5f8fb](https://github.com/vishalkhondre/test-first-fastapi-project/actions/runs/47086725336) | Add the workflow | 17 passed |
| [4af95e0](https://github.com/vishalkhondre/test-first-fastapi-project/actions/runs/47086899469) | Expect 201 | 1 failed, 16 passed |
| [52a9f15](https://github.com/vishalkhondre/test-first-fastapi-project/actions/runs/47087055419) | Restore 200 | 17 passed |

GitHub may ask you to sign in to view logs, and logs can expire. The [failed assertion in step 4](#4-make-one-test-fail-on-purpose) shows the key lines from the second run. If you have Docker, you can also [run the checks locally](quality-gates.md#6-run-the-whole-check) after starting a fresh practice stack as in chapter 9.

## Try it

Did the first and third commits leave exactly the same files? Run these commands immediately after the three commits above.

```bash
git log -3 --oneline
git diff --exit-code HEAD^^ HEAD
```

The log shows three commits. The comparison should print nothing. `HEAD^^` means the first parent of the first parent of the current commit. The two snapshots match even though their histories differ.

## If it failed

- **The push is rejected.** Check `git remote get-url --push practice`. Make sure you’re signed in to the account that owns the repository and can push workflow files. If Git says `non-fast-forward`, the remote `ci-practice` branch has history your local branch doesn’t include. Use a fresh destination branch name for all three pushes. Don’t force a push over existing work.
- **No run appears.** Open the `ci-practice` branch on GitHub and check that `.github/workflows/ci.yml` is there. Check the Actions tab for a workflow syntax error or a repository policy that prevents runs.
- **The job fails before pytest.** Open the first failed step. A failed image build or migration won’t be fixed by changing the health assertion. Find the first error above the exit message.
- **The intentional failure passes.** Compare the run’s commit ID with `git rev-parse --short HEAD`. Run `git show HEAD -- tests/test_health.py` and check that the pushed commit actually changed the assertion.
- **The final run still expects 201.** Check the commit ID again. You may have reopened the failed run instead of the new one.

## Checkpoint

```bash
git diff --exit-code refs/tags/ch-continuous-integration HEAD -- . ':(exclude)README.md' ':(exclude)LICENSE'
git status --short
```

Both commands should be quiet apart from a deliberate port change in the comparison. The only lasting addition since chapter 9 is the workflow. The two exercise commits cancel each other out.

## Check yourself

<!-- course-check -->
### Why keep the list of quality checks in check.sh?

The runner and your terminal use the same script. When you add a check, you only have to change that list once.

### Can a failed check prevent a push?

This check starts after the push arrives. It reports a result. We haven’t configured a rule that blocks a merge.

### If the tests pass, why bother running Alembic?

The fixture creates tables directly from the models. A broken migration could stop a fresh installation even when the tests pass.
<!-- /course-check -->

## Further reading

See GitHub’s [workflow syntax reference](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax) and [guide to reading workflow logs](https://docs.github.com/en/actions/how-tos/monitor-workflows/use-workflow-run-logs).

## Next

The runner builds Flagpost and throws the environment away. In [chapter 11](production-image-and-deploy.md) you’ll prepare an image to run outside your development setup.
