const fs=require("node:fs"),path=require("node:path");
const read=f=>fs.readFileSync(path.join(__dirname,f),"utf8").replace(/^\uFEFF/,"");
const s=read("player.html").replace("/*SCENE*/",()=>read("shots.js")).replace("/*SOUND*/",()=>read("sound.js"));
fs.writeFileSync(process.argv[2]||path.join(__dirname,"Sector-07.html"),s);
