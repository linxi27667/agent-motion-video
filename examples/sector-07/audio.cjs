const fs=require("node:fs"), channels=require("./sound.js")();
const n=channels[0].length,b=Buffer.alloc(44+n*4);
b.write("RIFF");b.writeUInt32LE(b.length-8,4);b.write("WAVEfmt ",8);
b.writeUInt32LE(16,16);b.writeUInt16LE(1,20);b.writeUInt16LE(2,22);
b.writeUInt32LE(48000,24);b.writeUInt32LE(192000,28);b.writeUInt16LE(4,32);
b.writeUInt16LE(16,34);b.write("data",36);b.writeUInt32LE(n*4,40);
for(let i=0;i<n;i++)for(let k=0;k<2;k++)b.writeInt16LE(Math.round(channels[k][i]*32767),44+i*4+k*2);
fs.writeFileSync(require("node:path").join(__dirname,"sector.wav"),b);
