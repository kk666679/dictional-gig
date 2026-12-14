const {getConfig} = require('C:/Users/kurni/AppData/Local/npm-cache/_npx/d66c5096c7023bfb/node_modules/@shadcn/registry/dist/get-config.js');
(async () => {
  try {
    const c = await getConfig(process.cwd());
    console.log('CONFIG OK:', JSON.stringify(c, null, 2));
  } catch (e) {
    console.log('ERR:', e.message);
    console.log(e.stack);
  }
})();
