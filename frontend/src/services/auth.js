// Two interchangeable providers: "local" (demo API) and "cognito" (Amazon Cognito User Pool).
import { CognitoUserPool, CognitoUser, AuthenticationDetails, CognitoUserAttribute } from 'amazon-cognito-identity-js'

export const MODE = import.meta.env.VITE_AUTH_MODE || 'local'
const API = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/$/, '')

const pool = MODE === 'cognito'
  ? new CognitoUserPool({ UserPoolId: import.meta.env.VITE_COGNITO_USER_POOL_ID, ClientId: import.meta.env.VITE_COGNITO_CLIENT_ID })
  : null

const cognitoUser = (email) => new CognitoUser({ Username: email.trim().toLowerCase(), Pool: pool })
const wrap = (fn) => new Promise((resolve, reject) => fn((err, res) => (err ? reject(new Error(err.message || String(err))) : resolve(res))))

async function localCall(path, body) {
  const r = await fetch(API + path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
  const data = await r.json().catch(() => ({}))
  if (!r.ok) throw new Error(data.error || 'Request failed')
  return data
}

export async function signIn(email, password) {
  if (MODE === 'local') {
    const { token } = await localCall('/auth/login', { email, password })
    sessionStorage.setItem('wf_token', token)
    return
  }
  const user = cognitoUser(email)
  await wrap((cb) => user.authenticateUser(new AuthenticationDetails({ Username: email.trim().toLowerCase(), Password: password }), {
    onSuccess: (s) => cb(null, s), onFailure: (e) => cb(e),
    newPasswordRequired: () => cb(new Error('A new password is required. Use "Forgot password" in the Cognito console.')),
  }))
}

export async function signUp(name, email, password) {
  if (MODE === 'local') {
    const { token } = await localCall('/auth/register', { name, email, password })
    sessionStorage.setItem('wf_token', token)
    return { confirmed: true }
  }
  await wrap((cb) => pool.signUp(email.trim().toLowerCase(), password, [
    new CognitoUserAttribute({ Name: 'email', Value: email.trim().toLowerCase() }),
    new CognitoUserAttribute({ Name: 'name', Value: name }),
  ], null, cb))
  return { confirmed: false }
}

export const confirmSignUp = (email, code) => wrap((cb) => cognitoUser(email).confirmRegistration(code.trim(), true, cb))
export const resendCode = (email) => wrap((cb) => cognitoUser(email).resendConfirmationCode(cb))

export function getToken() {
  if (MODE === 'local') return Promise.resolve(sessionStorage.getItem('wf_token'))
  return new Promise((resolve) => {
    const user = pool.getCurrentUser()
    if (!user) return resolve(null)
    user.getSession((err, session) => resolve(!err && session?.isValid() ? session.getIdToken().getJwtToken() : null))
  })
}

export function signOut() {
  if (MODE === 'local') sessionStorage.removeItem('wf_token')
  else pool.getCurrentUser()?.signOut()
}
