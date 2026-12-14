import { readFileSync } from 'node:fs'
import assert from 'node:assert/strict'
import { createClient } from 'genlayer-js'
import { testnetClarke as chain } from 'genlayer-js/chains'
import { CalldataAddress } from 'genlayer-js/types'
import { createPublicClient, http, hexToBytes, keccak256, toBytes } from 'viem'

const data = JSON.parse(readFileSync('site/clarke.json', 'utf8'))
const client = createClient({chain})
const rpc = createPublicClient({chain, transport: http()})
const consensus = chain.consensusMainContract
assert.equal(await rpc.readContract({...consensus, functionName: 'addressManager'}),
  '0xA79dA7c238905fD0F10298cD579B0733ad1B1d0E')
const event = keccak256(toBytes('CreatedTransaction(bytes32,uint256)'))
assert.deepEqual(data.transactions.map(t => t.key),
  ['deploy', 'match-1', 'mismatch-1', 'missing-1', 'yanked-1'])
for (const {key, hash, id, record} of data.transactions) {
  const receipt = await rpc.getTransactionReceipt({hash})
  assert.equal(receipt.status, 'success')
  assert.equal(receipt.from.toLowerCase(), data.issuer.toLowerCase())
  assert(receipt.logs.some(l => l.address.toLowerCase() === consensus.address.toLowerCase()
    && l.topics[0] === event && l.topics[1] === id))
  const tx = await client.getTransaction({hash: id})
  assert(['ACCEPTED','FINALIZED'].includes(tx.statusName))
  assert.equal(tx.txExecutionResultName, 'FINISHED_WITH_RETURN')
  assert.equal(tx.sender, data.issuer)
  assert.equal(tx.recipient, data.contract)
  if (key === 'deploy') {
    assert.equal(tx.txDataDecoded.code, readFileSync('contract.py', 'utf8'))
  } else {
    const raw = await client.readContract({address: data.contract, functionName: 'read',
      args: [new CalldataAddress(hexToBytes(data.issuer)), key]})
    assert.deepEqual(JSON.parse(raw), record)
    assert.equal(record.verdict, key.split('-')[0].toUpperCase())
    assert(Buffer.from(tx.eqBlocksOutputs.slice(2), 'hex').includes(Buffer.from(raw)))
  }
  console.log(key, tx.statusName, tx.txExecutionResultName, tx.resultName)
}
