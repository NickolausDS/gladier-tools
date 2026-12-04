# Integration tests

These tests run against the live Globus services (Auth, Flows, Transfer) using the Globus Tutorial
Collections 1 and 2. They deploy and run real flows. They are marked `integration`, and skip
themselves when their credentials aren't set, so a plain `pytest` run (and CI) does not exercise
them.

They need a confidential client which can use the tutorial collections.
```bash
export GLADIER_CLIENT_ID=<client id>
export GLADIER_CLIENT_SECRET=<client secret>

pytest -m integration gladier_tools/tests/integration
```
