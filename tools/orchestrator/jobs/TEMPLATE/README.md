# How a job is made

Copy this folder to `jobs/<name>`, fill `job.json`, put the material in `source/` and write `check.py`: it gets the folder of the work as its first argument and ends with 0 only if all is well. It has to notice by itself that its tests are all there: see `required.py` in the other jobs.

`python`: `own` or `project`. `reads`: `[]` or `["git"]`. Authorizations are not written here: the owner gives them with `connect` and `authorize`.
