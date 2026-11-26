# Demo Sample Documents

The `demo_samples/` directory contains three fictional, professional engineering
documents for a fictional organization called Northstar Analytics:

- System architecture
- REST API reference
- Incident analysis

They are loaded into the persistent `public-demo` owner by running
`python -m backend.seed_demo`. The Render start command runs that same
idempotent command before starting the API, so the public sample library is
available after each restart without creating duplicate chunks.

The separate files in this directory are existing local development data.
They are not used as public demo seeds.
