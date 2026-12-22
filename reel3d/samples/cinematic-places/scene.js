// Camera crew + places demo for the web 3D style (reel3d/cine.js, reel3d/places.js): one buddy,
// four places, a storyboarded shot list. It shows how the tools are called, not a Reel's content.
export default async function (kit) {
  const {layer, headline, fade} = kit;
  const Wd = await import('/reel3d/world.js');
  const C = await import('/reel3d/cine.js');
  const P = await import('/reel3d/places.js');
  kit.post({bloom: .35, threshold: .85, dof: true, aperture: .0009});   // the film finish: glow, focus, contact shadows
  const D = C.director({handheld: .3, opener: 'rush'});   // the first shot arrives with a controlled crash-in
  const hero = () => new Wd.Buddy({hat: 'beanie', seed: 3});   // the same buddy in every place
  const stand = (b, [x, y, z]) => b.g.position.set(x, y + 1.45, z);   // its centre sits 1.45 above its feet

  const home = D.place('home', {sky: 'lamplight'}); const h = P.bedroom(home);
  const b1 = hero(); stand(b1, h.stage); b1.g.rotation.y = .3; home.add(b1.g);
  const road = D.place('street', {sky: 'street_night'}); const s = P.street(road);
  const b2 = hero(); stand(b2, s.stage); road.add(b2.g);
  const store = D.place('shop', {sky: 'lamplight'}); const k = P.shop(store);
  const b3 = hero(); stand(b3, k.stage); b3.g.rotation.y = -.25; store.add(b3.g);
  const green = D.place('park', {sky: 'day'}); const q = P.park(green);
  const b4 = hero(); stand(b4, q.stage); green.add(b4.g);

  D.shot(0, 3, 'home', b1.g, {size: 'wide', angle: 'high', move: 'dolly_in'});
  D.shot(3, 5.5, 'home', b1.g, {size: 'close', move: 'arc_left'});
  D.shot(5.5, 8.5, 'street', b2.g, {size: 'full', angle: 'low', move: 'track+truck_right', into: 'whip_right'});
  D.shot(8.5, 11, 'street', b2.g, {size: 'establishing', angle: 'high', move: 'crane_down'});
  D.shot(11, 14, 'shop', b3.g, {size: 'medium', angle: 'eye', move: 'dolly_in', into: 'push'});
  D.shot(14, 16, 'shop', b3.g, {size: 'ecu', move: 'static', into: 'smash'});   // the reveal lands punched in (a smash works inside one place)
  D.shot(16, 19, 'park', b4.g, {size: 'full', angle: 'eye', move: 'dolly_in'});   // a plain cut to a new place becomes a blend
  console.log('FILM_CHECK', JSON.stringify(D.check(19)));

  // every character's pose as a pure function of t (cine.js calls it, so frames can render in any order)
  const animate = t => {
    b1.set(t < 3 ? 'worried' : 'shocked', t); b1.pose(t, {bob: .6});
    b2.g.position.x = s.stage[0] + Math.max(0, Math.min(1, (t - 5.5) / 3)) * 3; b2.set('determined', t); b2.pose(t, {walk: t > 5.5 && t < 8.5 ? 1 : 0});
    b3.set('grin', t); b3.pose(t, {bob: 1});
    b4.set('grin', t); b4.pose(t, {bob: .8});
  };

  const L = layer('dark');
  const t1 = headline(L, 'FOUR PLACES', ['PLACES'], null, 230, 300);
  L.fit();
  return {
    duration: 19, bpm: 96, cover: .6,
    events: [{t: 5.4, kind: 'whoosh'}, {t: 10.9, kind: 'whoosh'}],
    frame(t) {
      D.at(t, animate);   // poses the characters itself (shot start, then t), then sets the camera
      L.show(t < 3); fade(t1, t, 0, 3);
    },
  };
}
