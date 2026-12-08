// Authenticated backup encryption. The AES key stays in the user's private profile.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),{once}=require('node:events');
const src=path.resolve(process.argv[2]||''),dest=path.resolve(process.argv[3]||'');
const keyPath=path.join(process.env.USERPROFILE,'.codex/private/russia-rp-unified/renderer-source-aes256.key');
async function hash(p){const h=crypto.createHash('sha256');for await(const b of fs.createReadStream(p))h.update(b);return h.digest();}
async function main(){
 if(!src.endsWith('.zip')||!dest.endsWith('.zip.enc')||src===dest||fs.existsSync(dest))throw Error('Use a new ZIP backup destination');
 fs.mkdirSync(path.dirname(keyPath),{recursive:true});if(!fs.existsSync(keyPath))fs.writeFileSync(keyPath,crypto.randomBytes(32),{flag:'wx',mode:0o600});
 const key=fs.readFileSync(keyPath);if(key.length!==32)throw Error('Invalid private key');
 const size=fs.statSync(src).size,plainHash=await hash(src),iv=crypto.randomBytes(12),header=Buffer.alloc(60);
 header.write('RRPBK01\0',0,'binary');iv.copy(header,8);header.writeBigUInt64LE(BigInt(size),20);plainHash.copy(header,28);
 const pending=dest+'.pending',out=fs.createWriteStream(pending,{flags:'wx'}),cipher=crypto.createCipheriv('aes-256-gcm',key,iv);cipher.setAAD(header);out.write(header);
 for await(const b of fs.createReadStream(src)){if(!out.write(cipher.update(b)))await once(out,'drain');}
 out.write(cipher.final());out.write(cipher.getAuthTag());out.end();await once(out,'finish');
 // Independently decrypt/hash the complete ciphertext without producing another plaintext copy.
 const stat=fs.statSync(pending),fd=fs.openSync(pending,'r'),tag=Buffer.alloc(16);fs.readSync(fd,tag,0,16,stat.size-16);fs.closeSync(fd);
 if(stat.size!==size+76)throw Error('Encrypted size mismatch');
 const decoder=crypto.createDecipheriv('aes-256-gcm',key,iv);decoder.setAAD(header);decoder.setAuthTag(tag);const h=crypto.createHash('sha256');let n=0;
 for await(const b of fs.createReadStream(pending,{start:60,end:stat.size-17})){const p=decoder.update(b);n+=p.length;h.update(p);}
 const tail=decoder.final();n+=tail.length;h.update(tail);if(n!==size||!h.digest().equals(plainHash))throw Error('Backup decryption verification failed');
 fs.renameSync(pending,dest);const report={schema:'rrp-encrypted-backup-v1',format:'AES-256-GCM',file:dest,bytes:stat.size,sha256:(await hash(dest)).toString('hex'),plaintextSHA256:plainHash.toString('hex'),roundTripVerified:true,keyUploaded:false};
 fs.writeFileSync(dest+'.json',JSON.stringify(report,null,2));console.log(JSON.stringify(report));
}
main().catch(e=>{console.error(e.message);process.exitCode=1;});
