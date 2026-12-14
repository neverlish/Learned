const { PrismaClient } = require('@prisma/client');
const { createApp } = require('./app');

const prisma = new PrismaClient();
const app = createApp({ prisma, logger: console });
const port = Number(process.env.PORT || 3000);
const server = app.listen(port, () => console.info(`Argus API listening on ${port}`));

async function shutdown() {
  server.close(async () => {
    await prisma.$disconnect();
    process.exit(0);
  });
}
process.on('SIGINT', shutdown);
process.on('SIGTERM', shutdown);
