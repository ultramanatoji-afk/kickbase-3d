const CACHE='kickbase-shell-4.2.0-dev';
const SHELL=['./vendor/three.module.js','./vendor/three.core.js','./engine.mjs?v=4.2.0-dev','./index.html','./manifest.webmanifest','./icon-180.png','./icon-192.png','./icon-512.png'];

self.addEventListener('install',event=>{
  event.waitUntil((async()=>{
    const cache=await caches.open(CACHE);
    await Promise.all(SHELL.map(url=>cache.add(new Request(url,{cache:'reload'}))));
    await self.skipWaiting();
  })());
});

self.addEventListener('activate',event=>{
  event.waitUntil((async()=>{
    const keys=await caches.keys();
    await Promise.all(keys.filter(k=>k.startsWith('kickbase-shell-')&&k!==CACHE).map(k=>caches.delete(k)));
    await self.clients.claim();
  })());
});

self.addEventListener('fetch',event=>{
  const req=event.request;
  if(req.method!=='GET')return;
  const url=new URL(req.url);

  // Always ask the network for page navigations so a home-screen launch gets
  // the newest index.html. Cache is only the offline fallback.
  const moduleRequest=url.origin===self.location.origin&&url.pathname===new URL('./engine.mjs',self.registration.scope).pathname;
  if(req.mode==='navigate'||moduleRequest){
    const key=moduleRequest?req:'./index.html';
    event.respondWith((async()=>{
      try{
        const fresh=await fetch(req,{cache:'no-store'});
        if(fresh&&fresh.ok){
          const cache=await caches.open(CACHE);
          await cache.put(key,fresh.clone()).catch(()=>{});
        }
        return fresh;
      }catch{
        return (await caches.match(key)) || Response.error();
      }
    })());
    return;
  }

  // Local app assets: cache-first, refresh in the background.
  if(url.origin===self.location.origin){
    event.respondWith((async()=>{
      const cached=await caches.match(req);
      const network=fetch(req,{cache:'no-cache'}).then(async res=>{
        if(res&&res.ok){const cache=await caches.open(CACHE);cache.put(req,res.clone()).catch(()=>{});}
        return res;
      }).catch(()=>null);
      return cached || await network || Response.error();
    })());
  }
});
