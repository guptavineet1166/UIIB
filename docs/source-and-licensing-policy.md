# Source, provenance, and licensing policy

## Required source manifest fields

For every source dataset and every ingested file, record:

- canonical project and dataset URL;
- repository owner and repository URL where applicable;
- immutable commit, tag, dataset revision, or release identifier;
- exact path, filename, format, byte size, and SHA-256 checksum;
- retrieval timestamp and retrieval method;
- dataset licence and code licence separately;
- file-level licence evidence URI and inspected passage;
- attribution, share-alike, non-commercial, privacy, and redistribution conditions;
- upstream datasets embedded or derived within the source;
- transformations applied and adapter version.

## Licence states

- `verified`: applicable licence evidence inspected for the exact source scope.
- `unverified`: licence claim found but scope or applicability not established.
- `restricted`: terms prohibit the intended use or require additional conditions.
- `unknown`: no reliable licence evidence located.

Do not infer dataset rights from a repository's software licence. Do not assume that a dataset card's general licence statement covers every third-party file or upstream dataset.

## Data handling

The repository scaffold contains no third-party records. Before adding records, assess personal data, sensitive content, terms of service, retention, redistribution, and whether derived-only storage is required. Keep access-restricted source data out of public Git history.
