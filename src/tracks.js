// The two cities. Plain data: circuit, atmosphere and city layout all read from here. Colours are linear RGB.
const WHITE = [1, .86, .70], CYAN = [.55, .85, 1], MAG = [1, .56, .80], AMB = [1, .60, .28], PALE = [.74, .62, .54], RED = [1, .15, .09];
// section fields (start, tunnel, bridge, hairpin, zones) name control points of the circuit by index
export const TRACKS = [{
  id: 'tokyo', name: 'TOKYO', native: '東京', lang: 'ja', kind: 'Bay circuit', km: 6.1,
  blurb: 'Neon canyons, a cable-stayed bridge across the bay and a hairpin under the towers. Fast and flowing.',
  models: [['city.glb', 4.6e6]], signs: 'signs.webp',
  cp: [ // x, height, z — start straight, bay sweep, viaduct, tunnel, hairpin, esses
    [-520, 4, 0], [-200, 4, 0], [120, 4, 0], [430, 5, 6], [690, 11, 70], [890, 22, 220], [985, 34, 430], [965, 43, 650], [830, 48, 830],
    [640, 48, 935], [450, 44, 985], [290, 42, 1075], [130, 40, 1170], [-70, 34, 1215], [-320, 24, 1220], [-600, 15, 1220], [-880, 10, 1218],
    [-1110, 8, 1180], [-1235, 8, 1060], [-1215, 8, 925], [-1090, 10, 850], [-930, 16, 800], [-835, 21, 690], [-880, 20, 555], [-1015, 14, 450], [-1120, 9, 320], [-1105, 6, 160], [-1000, 4.6, 45], [-800, 4, 0],
  ],
  start: 0, tunnel: [13, 16], bridge: [5, 9], hairpin: [17, 20], towers: [1277, 1571, 1865],
  zones: [[28, WHITE], [4, CYAN], [9, MAG], [13, CYAN], [16, AMB], [21, MAG], [26, WHITE]],
  mood: { // haze: two low tones, a third laid over them, zenith. tint: light rising from the streets. lamp: warm shop interiors. neon: tube colours. edge: barrier light on straights and in bends, road studs. arrow: chevrons in gentle and tight bends. lacquer: lantern light on painted timber
    haze: [[.050, .034, .098], [.125, .038, .085], [.0, .030, .052], [.0105, .0125, .028]], dens: .00108, clouds: [[.12, .040, .095], [.030, .075, .125]],
    tint: [[1, .30, .55], [.25, .72, 1], [1, .55, .22]], neon: [[1, .12, .10], [1, .42, .06], [.05, .75, 1], [.36, .22, 1], [1, .07, .5]], edge: [[.05, .62, 1], [1, .06, .32], [.12, .75, 1]], beams: [[.5, .75, 1], [1, .5, .7]], lamp: [[1, .72, .42]], arrow: [[1, .36, .02], [1, .05, .05]], lacquer: [[1, .50, .18]],
  },
  bay: [1290, 600, 760, 640],   // centre x, z and radii of the water
  near: ['b_megablock', 'b_market', 'b_midrise', 'b_slab', 'b_midrise', 'b_cantilever', 'b_megablock'], tall: ['b_finned', 'b_twisted', 'b_twin', 'b_diagrid', 'b_cylinder', 'b_slab', 'b_finned', 'b_cantilever', 'b_twisted'],
  landmarks: [['b_spire', -330, 640, 1.45, .3], ['b_arcology', -1010, 990, 1.25, 0], ['b_spire', 1010, -60, 1.1, .1], ['b_arcology', 330, 560, 1.7, .4], ['b_arcology', -260, -260, 1.5, 0], ['b_twin', 560, 760, 1.3, 1.1]],   // name, x, z, scale, yaw
  // air traffic: start x, height, start z, direction x, z; towers taller than a lane leave it a corridor
  lanes: [[-1500, 95, 380, 1, 0], [-1500, 120, 392, -1, 0], [450, 130, -900, 0, 1], [466, 150, -900, 0, -1], [-1500, 170, -140, 1, 0], [-640, 110, -900, 0, 1], [-628, 128, -900, 0, -1], [600, 190, -900, .25, .97], [-1500, 85, 1110, 1, .08], [1480, 140, -900, 0, 1]],
  lights: [[-330, 640], [1010, -60], [330, 560], [-1010, 990], [1900, 900]],   // searchlights
  skybridges: (start, hairpin) => [start + 420, start + 640, 2300, 2520, hairpin + 160, hairpin + 420, 5100, 5420],
}, {
  id: 'chongqing', name: 'CHONGQING', native: '重庆', lang: 'zh-Hans', kind: 'Mountain circuit', km: 7.3,
  blurb: 'A city stacked on hillsides in the fog. Over the great arch, down the spiral interchange, under the river and back up through the old town.',
  models: [['city.glb', 4.6e6], ['chongqing.glb', 11.2e6]], signs: 'signs-chongqing.webp',
  cp: [ // ridge straight, arch bridge, spiral, south bank esses, river tunnel, old-town climb
    [-520, 36, 0], [-300, 36, 0], [-80, 36, 0], [140, 36, 0], [350, 37, 0], [540, 41, -55], [735, 46, -45], [880, 51, 90], [920, 54, 270], [920, 54, 410], [920, 54, 560], [920, 54, 720], [920, 54, 880], [920, 54, 1040],
    // one and a quarter turns down, 45 degrees a step, on a 122 m control circle about (798, 1190)
    [920, 52, 1190], [884, 49.5, 1276], [798, 47, 1312], [712, 44, 1276], [676, 41, 1190], [712, 38, 1104], [798, 35, 1068], [884, 32, 1104], [920, 29, 1190], [884, 26, 1276], [780, 23, 1318],
    [600, 19, 1300], [420, 16, 1200], [240, 14, 1110], [50, 13, 1150], [-130, 13, 1290], [-320, 13, 1350], [-520, 12, 1280], [-690, 11, 1215], [-850, 9, 1200], [-965, 5, 1115],
    [-985, -3, 975], [-985, -14, 840], [-985, -18, 700], [-985, -13, 560], [-990, -2, 430], [-1015, 8, 310], [-1090, 15, 215], [-1195, 21, 130], [-1240, 26, 0], [-1180, 30, -125], [-1050, 33, -160], [-920, 35, -90], [-760, 36, -10],
  ],
  start: 0, tunnel: [34, 39], bridge: [10, 13], hairpin: [42, 46], towers: [],
  zones: [[47, RED], [6, PALE], [13, RED], [25, PALE], [40, RED], [44, PALE]],
  mood: {
    haze: [[.036, .023, .025], [.084, .019, .019], [.011, .006, .007], [.010, .009, .012]], dens: .00140, clouds: [[.150, .024, .020], [.052, .026, .026]],
    tint: [[1, .13, .07], [1, .42, .24], [1, .08, .08]], neon: [[1, .05, .03], [1, .11, .04], [1, .72, .48], [1, .05, .03], [1, .04, .08]], edge: [[1, .05, .03], [1, .05, .03], [1, .10, .06]], beams: [[1, .16, .10], [1, .75, .60]], lamp: [[1, .50, .20]], arrow: [[1, .40, .02], [1, .40, .02]], lacquer: [[1, .26, .13]],
  },
  river: true, viaduct: [2064, 3225],   // the spiral stands clear of the hillside
  near: ['b_stilt', 'b_tenement', 'b_midrise', 'b_stilt', 'b_megablock', 'b_tenement', 'b_market'], tall: ['b_eave', 'b_lattice', 'b_slab', 'b_eave', 'b_finned', 'b_lattice', 'b_cylinder', 'b_twin', 'b_tenement'],
  landmarks: [['b_pagoda', 798, 1190, 1, .3], ['b_hongya', 610, 600, 1.15, 0], ['b_sail', 1130, 470, 1.25, -.25], ['b_pagoda', -640, 235, 1.25, .2], ['b_sail', 190, 420, 1.3, .1], ['b_pagoda', 330, 1420, 1.3, 0], ['b_hongya', -330, 572, 1.1, 0]],
  lanes: [[-1500, 135, 330, 1, 0], [-1500, 155, 342, -1, 0], [1350, 150, -900, 0, 1], [-1500, 175, -210, 1, 0], [-560, 160, -900, 0, 1], [-1500, 95, 740, 1, .02], [-1500, 112, 752, -1, -.02], [450, 185, -900, 0, -1]],
  lights: [[798, 1190], [1130, 470], [-640, 235], [190, 420], [330, 1420]],
  skybridges: () => [560, 3420, 3990, 4420],
}];
export const trackById = id => TRACKS.find(t => t.id === id) || TRACKS[0];
