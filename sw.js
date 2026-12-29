const CACHE='kickbase-shell-4.4.0-dev2-icon7';
const SHELL=['./spark.mjs?v=4.4.0-dev2','./profile.mjs?v=4.4.0-dev2','./vendor/three.module.js','./vendor/three.core.js','./engine.mjs?v=4.4.0-dev2','./index.html','./manifest.webmanifest?v=7','./icon-180.png?v=7','./icon-192.png?v=7','./icon-512.png?v=7'];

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
        const cached=await (await caches.open(CACHE)).match(key);
        // Static hosts can canonicalize /index.html to /. Navigations in
        // manual redirect mode reject a cached response with a redirect chain.
        if(cached?.redirected&&req.mode==='navigate'){
          return new Response(cached.body,{status:cached.status,statusText:cached.statusText,headers:cached.headers});
        }
        return cached||Response.error();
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
