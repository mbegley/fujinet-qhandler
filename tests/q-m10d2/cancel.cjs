const {chromium} = require('playwright');
const fs=require('fs');
const assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({headless:true});
 const [port,cwd]=process.argv.slice(2);
 const url='http://127.0.0.1:'+port;
 try {
  const page=await browser.newPage();
  page.setDefaultTimeout(5000);
  await page.goto(url+'/sql-schema?db=side&table=items');
  const button=name=>page.getByRole('button',{name,exact:true});
  await button('Edit definition').click();
  await page.locator('#editor').getByLabel('Affinity').last().selectOption('INTEGER');
  await button('Validate changes').click();
  await page.getByLabel('Type items to confirm').fill('items');
  fs.writeFileSync(cwd+'/arm','');
  await button('Apply change').click();
  await button('Cancel job').click();
  await page.getByText(/Job cancelled/).waitFor();
  console.log('Browser cancellation passed');
 } finally {await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
