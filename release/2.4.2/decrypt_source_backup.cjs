// Recover an authenticated source ZIP. Never print or upload the private AES key.
const fs=require('node:fs'),path=require('node:path'),os=require('node:os'),crypto=require('node:crypto');
const {Transform}=require('node:stream'),{pipeline}=require('node:stream/promises');
async function main(){
 if(process.argv.length<4||process.argv.length>5)throw Error('Usage: node decrypt_source_backup.cjs source.zip.enc restored.zip [privateKeyFile]');
 const src=path.resolve(process.argv[2]),dest=path.resolve(process.argv[3]);
 const keyFile=process.argv[4]||path.join(process.env.USERPROFILE||os.homedir(),'.codex/private/russia-rp-unified/renderer-source-aes256.key');
 if(src===dest||!dest.endsWith('.zip')||fs.existsSync(dest))throw Error('Choose a new ZIP output; existing files are never replaced');
 const stat=fs.statSync(src);if(stat.size<76)throw Error('Truncated encrypted backup');
 const fd=fs.openSync(src,'r'),header=Buffer.alloc(60),tag=Buffer.alloc(16);
 try{if(fs.readSync(fd,header,0,60,0)!==60||fs.readSync(fd,tag,0,16,stat.size-16)!==16)throw Error('Truncated backup metadata');}finally{fs.closeSync(fd);}
 if(!header.subarray(0,8).equals(Buffer.from('RRPBK01\0','binary')))throw Error('Unsupported backup format');
 const size=header.readBigUInt64LE(20);if(size>BigInt(Number.MAX_SAFE_INTEGER)||size+76n!==BigInt(stat.size))throw Error('Encrypted size mismatch');
 const key=fs.readFileSync(keyFile);if(key.length!==32)throw Error('Invalid private AES key');
 const decoder=crypto.createDecipheriv('aes-256-gcm',key,header.subarray(8,20));decoder.setAAD(header);decoder.setAuthTag(tag);
 const hash=crypto.createHash('sha256');let bytes=0;
 const verify=new Transform({transform(chunk,encoding,callback){bytes+=chunk.length;if(bytes>Number(size))return callback(Error('Oversized plaintext'));hash.update(chunk);callback(null,chunk);}});
 const pending=dest+'.pending-'+crypto.randomBytes(8).toString('hex');let created=false;
 try{
  const outFD=fs.openSync(pending,'wx',0o600);created=true;
  await pipeline(fs.createReadStream(src,{start:60,end:stat.size-17}),decoder,verify,fs.createWriteStream(pending,{fd:outFD,autoClose:true}));
  const digest=hash.digest();if(bytes!==Number(size)||!digest.equals(header.subarray(28,60)))throw Error('Decrypted ZIP hash mismatch');
  fs.copyFileSync(pending,dest,fs.constants.COPYFILE_EXCL);fs.unlinkSync(pending);created=false;
  console.log(JSON.stringify({file:dest,bytes,sha256:digest.toString('hex'),authenticationVerified:true,privateKeyUploaded:false}));
 }finally{if(created&&fs.existsSync(pending))fs.unlinkSync(pending);}
}
main().catch(e=>{console.error(e.message);process.exitCode=1;});
