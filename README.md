# Enterprise-Multi-Agent-Customer-Support-System

## Database configuration

Set `DATABASE_URL` in the project-root `.env` file to your PostgreSQL connection
string before initializing the database:

```env
DATABASE_URL=postgresql://username:password@host:5432/database_name
```

`app.config.Settings` loads this value from `.env` or the process environment.
Keep real credentials out of source control.

## Pinecone embeddings

The app uses Pinecone-hosted `llama-text-embed-v2` embeddings by default. This
model's default 1024 dimensions match the vector index configured in
`app/services/memory.py`. To override it, set `PINECONE_EMBEDDING_MODEL` to a
Pinecone-hosted embedding model with a compatible 1024-dimensional output.

The app uses Pinecone's vector API, so its index must be a vector index rather
than a document-schema index. It defaults to `enterprise-multi-agent-vectors`
and creates that index if it does not exist. If `.env` sets `PINECONE_INDEX`,
change it to `enterprise-multi-agent-vectors`; the existing document index is
left untouched.

## CI/CD

The GitHub Actions workflow runs on pushes and pull requests targeting `main`.
It installs the locked Python 3.13 dependencies, checks Python syntax, and runs
the test suite. Pushes to `main` (and manual runs on `main`) also build the
Docker image and deploy it to Amazon ECS.

Configure the following GitHub repository settings for deployment:

- Secret: `AWS_ROLE_ARN` (an AWS role configured for GitHub Actions OIDC)
- Variables: `AWS_REGION`, `ECR_REPOSITORY`, `ECS_TASK_DEFINITION`,
  `ECS_CONTAINER_NAME`, `ECS_CLUSTER`, and `ECS_SERVICE`

The ECS task definition must provide the application's runtime environment
variables, including `DATABASE_URL` and the required model/vector-store API
keys. Pull requests only run CI and do not access AWS credentials or deploy.