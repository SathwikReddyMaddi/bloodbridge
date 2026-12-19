import React from 'react'
import {test,expect} from 'vitest'
import {render,screen} from '@testing-library/react'
import Summary from './Summary'
test('shows requested group and urgency without donor contact',()=>{
 render(<Summary n={{city:'Hyderabad',component:'Plasma',units:2,group:'AB-',urgency:'Urgent',due:'2030-01-01',email:'hidden@example.invalid'}}/>)
 expect(screen.getByText('AB-')).toBeTruthy()
 expect(screen.getByText('Urgent')).toBeTruthy()
 expect(screen.queryByText(/hidden/)).toBeNull()
})
