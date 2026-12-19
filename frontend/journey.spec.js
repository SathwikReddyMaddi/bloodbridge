import {test,expect} from '@playwright/test'
import {readdirSync,readFileSync} from 'node:fs'
const origin='http://127.0.0.1:5191'
const stamp=Date.now()
async function account(browser,role){
 const page=await browser.newPage()
 const email=role+stamp+'@example.invalid', password='fixture-only-'+stamp
 await page.goto(origin+'/register')
 await page.getByLabel('email').fill(email)
 await page.getByRole('button',{name:'Create account'}).click()
 await page.getByLabel('code').waitFor()
 const dir='../backend/.browser-mail/'
 const mail=readdirSync(dir).map(f=>readFileSync(dir+f,'utf8')).find(s=>s.includes(email))
 const code=mail.split(/\r?\n\r?\n/)[1].trim().split(/\s/)[0]
 await page.getByLabel('email').fill(email)
 await page.getByLabel('code').fill(code)
 await page.getByLabel(/Password/).fill(password)
 await page.getByRole('button',{name:'Verify email'}).click()
 await page.getByRole('heading',{name:'Sign in'}).waitFor()
 await page.getByLabel('email').fill(email)
 await page.getByLabel(/Password/).fill(password)
 await page.getByRole('button',{name:'Sign in'}).click()
 await page.getByText('My dashboard').waitFor()
 return page
}
test('two verified accounts coordinate a fictional donation',async({browser})=>{
 const volunteer=await account(browser,'donor')
 const owner=await account(browser,'owner')
 await volunteer.getByText('Donor profile').click()
 await volunteer.getByLabel('name',{exact:true}).fill('Synthetic volunteer')
 await volunteer.getByLabel('Birth date').fill('1990-01-01')
 await volunteer.getByText('Continue').click()
 await volunteer.getByLabel('postal').fill('500001')
 await volunteer.getByText('Continue').click()
 for(const label of [/Available to donate/,/Receive matching/,/I consent/])await volunteer.getByLabel(label).check()
 await volunteer.getByText('Save profile').click()
 await volunteer.getByText(/Available for matching/).waitFor()
 await owner.getByText('Request blood').click()
 await owner.getByLabel(/Anonymous/).fill('Synthetic-'+stamp)
 await owner.getByLabel('units').fill('1')
 await owner.getByLabel('hospital').fill('Demo '+stamp)
 await owner.getByLabel(/Required by/).fill('2035-01-01T10:00')
 await owner.getByText('Submit request').click()
 await owner.getByText(/Demo /).first().waitFor()
 await volunteer.reload()
 await volunteer.getByRole('button',{name:'Accept',exact:true}).first().click()
 await volunteer.getByText('Withdraw').waitFor()
 await owner.reload()
 owner.on('dialog',dialog=>dialog.accept())
 await owner.getByText('Confirm donation').click()
 await expect(owner.getByText('Fulfilled',{exact:true})).toBeVisible()
 await volunteer.close()
 await owner.close()
})
