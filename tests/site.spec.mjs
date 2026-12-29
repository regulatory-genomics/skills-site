import { test, expect } from '@playwright/test';
import { execFileSync,spawn } from 'node:child_process';
let server;
test.use({launchOptions:{executablePath:process.env.CHROME_BIN},permissions:['clipboard-read','clipboard-write']});
test.beforeAll(async()=>{
  execFileSync('uv',['run','python','-m','skills_site','build','--source','tests/fixtures','--out','test-results/public/lab','--base-url','http://127.0.0.1:47821/lab/']);
  server=spawn('python3',['-m','http.server','47821','--bind','127.0.0.1','-d','test-results/public']);
});
test.afterAll(()=>server?.kill());
for(const width of [390,1280])test(`browse and install at ${width}`,async({page})=>{
  const errors=[];page.on('pageerror',err=>errors.push(err.message));
  await page.setViewportSize({width,height:850});
  await expect(async()=>{await page.goto('http://127.0.0.1:47821/lab/')}).toPass({timeout:5000});
  await page.keyboard.press('/');await page.keyboard.type('unmatched');await expect(page.locator('#empty')).toBeVisible();
  await page.getByRole('searchbox').fill('greeting');await page.locator('.entry').click();
  await page.getByRole('button',{name:'Copy npx command'}).click();
  expect(await page.evaluate(()=>navigator.clipboard.readText())).toContain('/lab/ --skill hello');
  expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);expect(errors).toEqual([]);
});