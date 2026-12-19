# Enterprise-Multi-Agent-Customer-Support-System

## Database configuration

Set `DATABASE_URL` in the project-root `.env` file to your PostgreSQL connection
string before initializing the database:

```env
DATABASE_URL=postgresql://username:password@host:5432/database_name
```

`app.config.Settings` loads this value from `.env` or the process environment.
Keep real credentials out of source control.