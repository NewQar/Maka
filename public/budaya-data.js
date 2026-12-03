// Budaya: the stories on the culture map. Each place has a layer, a spot (longitude, latitude) and a short story.
// month: festivals only. 1-12 for a fixed month, or 0 when it follows the lunar calendar and moves each year.
export const LAYERS = [
  { id: 'fest', name: 'Festivals', color: '#f2b84b' },
  { id: 'food', name: 'Food', color: '#ff7a59' },
  { id: 'craft', name: 'Craft', color: '#4fd1c5' },
  { id: 'arts', name: 'Music & dance', color: '#b794f6' },
  { id: 'land', name: 'Nature & heritage', color: '#68d391' },
  { id: 'people', name: 'People & words', color: '#63b3ed' }
];

export const PLACES = [
  // festivals
  { id: 'raya', layer: 'fest', month: 0, at: [101.69, 3.14], where: 'Everywhere', name: 'Hari Raya Aidilfitri', text: 'The end of Ramadan. Cities empty out as everyone goes balik kampung, back to their home towns. Open houses mean anyone can drop by for rendang, ketupat and lemang.', say: 'Selamat Hari Raya, maaf zahir dan batin' },
  { id: 'cny', layer: 'fest', month: 0, at: [100.273, 5.399], where: 'George Town, Penang', name: 'Chinese New Year', text: 'Fifteen days of reunion dinners, red packets and lion dances. In Penang the hillside temple of Kek Lok Si is lit with thousands of lights.', say: 'Gong xi fa cai' },
  { id: 'thaipusam', layer: 'fest', month: 0, at: [101.684, 3.237], where: 'Batu Caves, Selangor', name: 'Thaipusam', text: 'Hindu devotees climb the 272 steps of Batu Caves to honour Lord Murugan, many carrying kavadi as an act of faith and thanks.' },
  { id: 'deepavali', layer: 'fest', month: 0, at: [101.686, 3.128], where: 'Brickfields, Kuala Lumpur', name: 'Deepavali', text: 'The festival of lights. Oil lamps, colourful kolam drawn on the floor, new clothes and murukku shared with neighbours.', say: 'Happy Deepavali' },
  { id: 'kaamatan', layer: 'fest', month: 5, at: [116.11, 5.92], where: 'Penampang, Sabah', name: 'Kaamatan', text: 'Sabah’s harvest festival thanks the rice spirit. It ends with the Unduk Ngadau pageant and plenty of tapai, rice wine.', say: 'Kotobian tadau tagazo do Kaamatan' },
  { id: 'gawai', layer: 'fest', month: 6, at: [110.35, 1.55], where: 'Sarawak', name: 'Gawai Dayak', text: 'On 1 June the Dayak communities of Sarawak celebrate the rice harvest with longhouse gatherings, music and the ngajat dance.', say: 'Gayu guru gerai nyamai' },
  { id: 'rwmf', layer: 'fest', month: 6, at: [110.33, 1.74], where: 'Santubong, Sarawak', name: 'Rainforest World Music Festival', text: 'Musicians from around the world play at the foot of Mount Santubong, next to the Sarawak Cultural Village.' },
  { id: 'merdeka', layer: 'fest', month: 8, at: [101.694, 3.148], where: 'Dataran Merdeka, Kuala Lumpur', name: 'Hari Merdeka', text: 'On 31 August 1957 Malaya became independent. Every year the country marks it with parades, flags on every car and the cry of “Merdeka!”' },

  // food
  { id: 'nasilemak', layer: 'food', at: [101.70, 3.165], where: 'Kampung Baru, Kuala Lumpur', name: 'Nasi lemak', text: 'Rice cooked in coconut milk, with sambal, fried anchovies, peanuts, egg and cucumber. Breakfast, lunch or 2am. The unofficial national dish.' },
  { id: 'penangfood', layer: 'food', at: [100.335, 5.415], where: 'George Town, Penang', name: 'Char kway teow & assam laksa', text: 'Smoky wok-fried flat noodles and a sour, fishy laksa. Penang’s hawker food is a reason to visit on its own.' },
  { id: 'whitecoffee', layer: 'food', at: [101.08, 4.598], where: 'Ipoh, Perak', name: 'Ipoh white coffee', text: 'Beans roasted in margarine, served with condensed milk in old town kopitiams. Pair it with tau fu fa or bean sprout chicken.' },
  { id: 'kerabu', layer: 'food', at: [102.24, 6.13], where: 'Kota Bharu, Kelantan', name: 'Nasi kerabu', text: 'Blue rice, coloured with butterfly pea flowers, served with herbs, fish crackers and coconut. Kelantan on a plate.' },
  { id: 'lekor', layer: 'food', at: [103.13, 5.33], where: 'Kuala Terengganu', name: 'Keropok lekor', text: 'Chewy fish sausages, fried and dipped in chilli sauce. Sold by the bag at roadside stalls along the coast.' },
  { id: 'nyonyafood', layer: 'food', at: [102.25, 2.2], where: 'Melaka', name: 'Nyonya cooking', text: 'Peranakan food mixes Chinese and Malay kitchens: ayam pongteh, cendol with gula Melaka and pineapple tarts.' },
  { id: 'laksajohor', layer: 'food', at: [103.76, 1.47], where: 'Johor Bahru, Johor', name: 'Laksa Johor', text: 'A thick fish gravy served with spaghetti, yes spaghetti, often eaten with your hands. A Johor original.' },
  { id: 'tempoyak', layer: 'food', at: [102.42, 3.45], where: 'Temerloh, Pahang', name: 'Ikan patin tempoyak', text: 'River fish cooked in tempoyak, fermented durian. Temerloh is known as the home of ikan patin.' },
  { id: 'cilipadi', layer: 'food', at: [101.94, 2.72], where: 'Seremban, Negeri Sembilan', name: 'Masak lemak cili api', text: 'Bright yellow, coconut-rich and properly spicy. The signature taste of Negeri Sembilan’s Minang kitchens.' },
  { id: 'sarawaklaksa', layer: 'food', at: [110.345, 1.56], where: 'Kuching, Sarawak', name: 'Sarawak laksa & kolo mee', text: 'A sambal-belacan and coconut laksa with prawns and omelette strips, and springy dry kolo mee. Kuching breakfast staples.' },
  { id: 'hinava', layer: 'food', at: [116.07, 5.98], where: 'Kota Kinabalu, Sabah', name: 'Hinava', text: 'Raw fish cured in lime juice with ginger, shallots and bambangan seed. A Kadazan-Dusun favourite.' },

  // craft
  { id: 'batik', layer: 'craft', at: [102.27, 6.08], where: 'Kelantan & Terengganu', name: 'Batik', text: 'Patterns drawn or stamped with wax, then dyed. Malaysian batik is known for bold flowers, leaves and swirls rather than people or animals.' },
  { id: 'songket', layer: 'craft', at: [103.15, 5.30], where: 'Kuala Terengganu', name: 'Songket', text: 'Silk woven by hand with gold or silver thread. Once made for royalty, now worn at weddings and Raya.' },
  { id: 'wau', layer: 'craft', at: [102.29, 6.20], where: 'Kelantan', name: 'Wau bulan', text: 'The moon kite. Huge, hand-painted and built from bamboo, it flies after the harvest and appears on the 50 sen coin.' },
  { id: 'labu', layer: 'craft', at: [100.93, 4.77], where: 'Sayong, Kuala Kangsar, Perak', name: 'Labu sayong', text: 'Black clay water jars shaped like a gourd. Water stored in them stays cool.' },
  { id: 'mahmeri', layer: 'craft', at: [101.37, 2.86], where: 'Carey Island, Selangor', name: 'Mah Meri carving', text: 'The Mah Meri, an Orang Asli people, carve spirit figures and masks from wood. The masks are worn at Hari Moyang, their ancestors\u2019 day.' },
  { id: 'pua', layer: 'craft', at: [112.93, 2.02], where: 'Iban longhouses, Sarawak', name: 'Pua kumbu', text: 'Iban textiles woven on a backstrap loom. The patterns come from dreams and carry spiritual meaning.' },
  { id: 'rungus', layer: 'craft', at: [116.85, 6.88], where: 'Kudat, Sabah', name: 'Rungus beadwork', text: 'Fine beaded necklaces and belts made by Rungus women, worn with their dark traditional dress.' },
  { id: 'kebaya', layer: 'craft', at: [102.24, 2.185], where: 'Melaka & Penang', name: 'Nyonya kebaya & beaded shoes', text: 'Lace-edged blouses and slippers covered in tiny glass beads. Peranakan fashion at its finest.' },

  // music & dance
  { id: 'makyong', layer: 'arts', at: [102.22, 6.05], where: 'Kelantan', name: 'Mak Yong', text: 'Dance theatre with singing, acting and music, from the old courts of Kelantan. Recognised by UNESCO.' },
  { id: 'dikir', layer: 'arts', at: [102.12, 5.98], where: 'Kelantan', name: 'Dikir barat', text: 'A group sits and sings call-and-response verses, clapping and swaying together. Witty, fast and loud.' },
  { id: 'wayang', layer: 'arts', at: [102.33, 5.96], where: 'Kelantan', name: 'Wayang kulit', text: 'Shadow puppets cut from leather tell old stories behind a lit screen, with one puppet master voicing everyone.' },
  { id: 'zapin', layer: 'arts', at: [102.57, 2.04], where: 'Johor', name: 'Zapin', text: 'A dance with Arab roots, quick footwork and the sound of the gambus lute. Johor is its heartland.' },
  { id: 'dondang', layer: 'arts', at: [102.26, 2.21], where: 'Melaka', name: 'Dondang sayang', text: 'Love ballads sung as playful pantun verses, with violin and rebana drums. Recognised by UNESCO.' },
  { id: 'silat', layer: 'arts', at: [101.53, 3.07], where: 'Everywhere', name: 'Silat', text: 'The Malay martial art, part fighting style, part performance. You’ll see it at weddings with drums. Recognised by UNESCO.' },
  { id: 'sumazau', layer: 'arts', at: [116.14, 5.88], where: 'Sabah', name: 'Sumazau', text: 'The Kadazan-Dusun dance where arms rise and fall like a bird gliding, danced at Kaamatan and weddings.' },
  { id: 'ngajat', layer: 'arts', at: [111.46, 1.24], where: 'Sarawak', name: 'Ngajat', text: 'The Iban warrior dance, with hornbill feathers, shield and slow, powerful steps.' },
  { id: 'sape', layer: 'arts', at: [114.32, 4.18], where: 'Baram, Sarawak', name: 'Sape', text: 'The boat-shaped lute of the Orang Ulu. Its dreamy, looping tunes have become the sound of Sarawak.' },

  // nature & heritage
  { id: 'georgetown', layer: 'land', at: [100.34, 5.42], where: 'Penang', name: 'George Town', text: 'A UNESCO World Heritage city since 2008: clan houses, shophouses, temples, mosques and street art within a few streets.' },
  { id: 'melakaold', layer: 'land', at: [102.247, 2.196], where: 'Melaka', name: 'Historic Melaka', text: 'Once one of the busiest ports in Asia. Its old town is a UNESCO World Heritage Site, shared with George Town.' },
  { id: 'kinabalu', layer: 'land', at: [116.55, 6.075], where: 'Sabah', name: 'Mount Kinabalu', text: 'At 4,095 m, the highest mountain in Malaysia. Kinabalu Park is a UNESCO World Heritage Site and sacred to the Kadazan-Dusun.' },
  { id: 'mulu', layer: 'land', at: [114.92, 4.05], where: 'Sarawak', name: 'Gunung Mulu', text: 'Giant caves, limestone pinnacles and rainforest. A UNESCO World Heritage Site with one of the largest cave chambers on Earth.' },
  { id: 'lenggong', layer: 'land', at: [100.97, 5.10], where: 'Perak', name: 'Lenggong Valley', text: 'Where Perak Man, a skeleton around 10,000 years old, was found. A UNESCO World Heritage Site.' },
  { id: 'tamannegara', layer: 'land', at: [102.40, 4.38], where: 'Pahang', name: 'Taman Negara', text: 'One of the oldest rainforests in the world, with a canopy walkway high in the trees.' },
  { id: 'langkawi', layer: 'land', at: [99.80, 6.35], where: 'Kedah', name: 'Langkawi', text: 'Islands of ancient rock, mangroves and eagles. Langkawi is a UNESCO Global Geopark.' },
  { id: 'cameron', layer: 'land', at: [101.38, 4.47], where: 'Pahang', name: 'Cameron Highlands', text: 'Cool hills covered in tea plantations. The place to go when the heat gets too much.' },
  { id: 'sipadan', layer: 'land', at: [118.63, 4.11], where: 'Sabah', name: 'Sipadan', text: 'A tiny island above a deep reef wall, with turtles and barracuda. One of the most famous dive spots in the world.' },
  { id: 'sepilok', layer: 'land', at: [117.95, 5.86], where: 'Sandakan, Sabah', name: 'Sepilok', text: 'A rehabilitation centre where rescued orangutans learn to live in the forest again.' },

  // people & words
  { id: 'malay', layer: 'people', at: [101.45, 3.55], where: 'Everywhere', name: 'Bahasa Melayu', text: 'The national language, and the one everyone shares. Most Malaysians switch between two or three languages in a single sentence.', say: 'Terima kasih' },
  { id: 'hokkien', layer: 'people', at: [100.31, 5.44], where: 'Penang', name: 'Penang Hokkien', text: 'Penang’s street language, full of Malay and English words mixed in.', say: 'Kam sia' },
  { id: 'cantonese', layer: 'people', at: [101.10, 4.62], where: 'Ipoh & Kuala Lumpur', name: 'Cantonese', text: 'Heard in Ipoh and old KL, in markets and kopitiams, and on the TV dramas everyone grew up with.', say: 'Do jeh' },
  { id: 'tamil', layer: 'people', at: [101.70, 3.12], where: 'Everywhere', name: 'Tamil', text: 'Spoken in homes, temples, Tamil schools and the busy streets of Brickfields.', say: 'Nandri' },
  { id: 'kelantan', layer: 'people', at: [102.20, 6.11], where: 'Kelantan', name: 'Kelantanese Malay', text: 'A Malay dialect so different that other Malaysians often can’t follow it. Kelantanese are proud of that.' },
  { id: 'kadazan', layer: 'people', at: [116.09, 5.95], where: 'Sabah', name: 'Kadazan-Dusun', text: 'The largest group of peoples in Sabah, with their own languages, rice traditions and the Kaamatan festival.' },
  { id: 'iban', layer: 'people', at: [111.6, 1.6], where: 'Sarawak', name: 'Iban', text: 'The largest community in Sarawak, known for longhouses where a whole village lives under one long roof.' },
  { id: 'bajau', layer: 'people', at: [118.61, 4.48], where: 'Semporna, Sabah', name: 'Bajau Laut', text: 'Sea people who have lived on boats and stilt houses around Semporna for generations.' },
  { id: 'orangasli', layer: 'people', at: [101.30, 4.30], where: 'Peninsular Malaysia', name: 'Orang Asli', text: 'The first peoples of the peninsula, with around 18 groups such as the Temiar, Semai and Jakun, each with their own language.' }
];
