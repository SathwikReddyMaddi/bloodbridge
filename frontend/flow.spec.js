import {test,expect} from '@playwright/test'
for(const width of [390,768,1440])test('public and protected routes '+width,async({page})=>{
 await page.setViewportSize({width,height:900})
 await page.goto('http://127.0.0.1:5191')
 await expect(page.getByText('Active requests')).toBeVisible()
 await expect(page.locator('body')).toHaveJSProperty('scrollWidth',width)
 await page.screenshot({path:'../docs/home-'+width+'.png',fullPage:true})
 await page.getByText('Become a donor').click()
 await expect(page.getByRole('heading',{name:'Sign in'})).toBeVisible()
})

