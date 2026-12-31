const { chromium } = require('playwright');
(async()=>{
 const browser=await chromium.launch();
 try {
 const page=await browser.newPage();
 page.setDefaultTimeout(5000);
 await page.goto('http://127.0.0.1:'+process.argv[2]+'/sql-schema?db=orchard&table=t');
 const click=name=>page.getByRole('button',{name,exact:true}).click();
 await click('Rename table');
 await page.getByLabel('New table name').fill('harvest');
 await click('Preview SQL');
 await click('Apply change');
 await page.getByRole('button',{name:'Force and discard'}).waitFor();
 await page.screenshot({path:'schema-conflict.png',fullPage:true});
 }finally{await browser.close()}
})();
