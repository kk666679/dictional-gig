import "dotenv/config";
import { defineConfig, env } from "prisma/config";

export default defineConfig({
  schema: "prisma/schema.prisma",
  migrations: {
    path: "prisma/migrations",
  },
  datasource: {
    // New DB target for Prisma workflows; runtime app DB remains AML_DATABASE_URL (Alembic-managed).
    url: env("PRISMA_DATABASE_URL"),
  },
});
