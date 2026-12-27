"""Every text in the game, in English and Traditional Chinese.

Other languages show English.
"""
TEXTS = {
    'robust': ('Robust', '健壯'),
    'robust_text': ('Well cared for before birth. Needs drop a little slower and skills come a '
                    'little faster.', '出生前照顧得很好。需求掉得慢一點，技能學得快一點。'),
    'frail': ('Frail', '瘦弱'),
    'frail_text': ('Had a hard time before birth. Tires and hungers faster and falls ill more '
                   'often, until exercise makes up for it (level 4 Fitness, or Motor for children).',
                   '出生前吃了苦。比較容易累、容易餓，也容易生病。體能（兒童為動作技能）練到 4 級就會擺脫。'),
    'premature': ('Premature', '早產兒'),
    'premature_text': ('Born too early. Learns skills slower until the teen years.',
                       '太早出生。青少年之前技能學得比較慢，之後就會追上。'),
    # Moods. They hint at what the baby is without ever naming it.
    'human_care': ('Good for the Baby', '寶寶很舒服'),
    'human_care_text': ('This is doing the little one good.', '這樣對肚子裡的小傢伙很好。'),
    'human_harm': ('Hard on the Baby', '寶寶不太好受'),
    'human_harm_text': ('The little one takes this badly. Eat, rest and leave the bad habits for '
                        'later.', '這樣小傢伙吃不消。好好吃、好好睡，壞習慣先放一邊。'),
    'vampire_care': ('Night Kicks', '夜裡特別有精神'),
    'vampire_care_text': ('Dark skies and something red to drink: the little one is wide awake and '
                          'content.', '夜色，還有紅紅的飲料……小傢伙醒著，而且很滿足。'),
    'vampire_harm': ('Too Bright in There', '寶寶在躲光'),
    'vampire_harm_text': ('Sunlight, heat, garlic: the little one shrinks away from all of it.',
                          '陽光、熱氣、大蒜，小傢伙一樣都受不了，直往裡面縮。'),
    'werewolf_care': ('A Hearty Appetite', '寶寶胃口大開'),
    'werewolf_care_text': ('Meat, movement, a full moon: the little one kicks for more.',
                           '肉、跑跑跳跳、圓圓的月亮，小傢伙踢著肚子還想要更多。'),
    'werewolf_harm': ('A Growling Belly', '肚子裡在低吼'),
    'werewolf_harm_text': ('That was not your stomach. The little one cannot stand hunger, and '
                           'some herbs even less.',
                           '那不是你的肚子在叫。小傢伙最受不了挨餓，更受不了某些草藥。'),
    'mermaid_care': ('Gentle Waves', '寶寶在悠游'),
    'mermaid_care_text': ('Near water, or after a taste of the sea, the little one turns happy '
                          'somersaults.', '碰到水，或是吃到海味，小傢伙就開心得翻跟斗。'),
    'mermaid_harm': ('Drying Out', '寶寶覺得好乾'),
    'mermaid_harm_text': ('Hot and dry is all wrong. The little one longs for water.',
                          '又熱又乾，全都不對。小傢伙好想碰水。'),
    'witch_care': ('A Tingle Inside', '肚子裡麻麻癢癢'),
    'witch_care_text': ('With a little magic in the air, tiny sparks dance under your hand.',
                        '周圍有一點魔法，手放在肚子上，就感覺到小小的火花在跳。'),
    'witch_harm': ('Sparks Flying', '寶寶快冒火花了'),
    'witch_harm_text': ('Too much wild magic, or too little sleep. The little one cannot hold it '
                        'in.', '魔力太亂，或是太累了。小傢伙快要控制不住。'),
    'alien_care': ('Listening to the Stars', '寶寶在聽星星'),
    'alien_care_text': ('Under the night sky the little one goes still, as if someone were calling '
                        'from far away.', '在夜空下，小傢伙靜了下來，好像遠方有誰在呼喚。'),
    'alien_harm': ('Not Used to This World', '寶寶水土不服'),
    'alien_harm_text': ('Germs and fumes hit the little one harder than they should.',
                        '病菌和毒氣，對小傢伙的影響比一般寶寶大得多。'),
    'fairy_care': ('In Full Bloom', '寶寶像花一樣舒展'),
    'fairy_care_text': ('Sunshine, plants, fresh air: the little one flutters with joy.',
                        '陽光、植物、新鮮空氣，小傢伙高興得輕輕拍動。'),
    'fairy_harm': ('Wilting', '寶寶蔫了'),
    'fairy_harm_text': ('Dirt, smog and fumes: the little one droops like a flower without '
                        'water.', '髒亂、霧霾、毒氣，小傢伙像缺水的花一樣垂了下來。'),
    'near_loss': ('Something Is Wrong', '不太對勁'),
    'near_loss_text': ('The baby is very weak. If this goes on, you could lose it. Good care can '
                       'still turn it around.',
                       '寶寶非常虛弱，再這樣下去可能保不住。現在好好照顧，還來得及。'),
    'near_labor': ('Early Contractions', '肚子一陣陣發緊'),
    'near_labor_text': ('The baby is struggling and may come too soon. Good care lowers the risk.',
                        '寶寶過得很辛苦，可能會提早出來。好好照顧可以降低風險。'),
    'overdue': ('In No Hurry', '寶寶還不想出來'),
    'overdue_text': ('It is so comfortable in there that nobody wants to leave yet. It will not be '
                     'long.', '裡面太舒服了，還捨不得出來。不過也快了。'),
    'grief': ('An Empty Cradle', '空著的搖籃'),
    'grief_text': ('A little one did not make it.', '有個小傢伙沒能來到這個世界。'),
    'chest': ('A Tighter Fit', '胸口漲漲的'),
    'chest_text': ('Full and tender. That top used to fit better.',
                   '又漲又敏感，衣服好像又變緊了。'),
    'hips': ('Making Room', '臀部變寬了'),
    'hips_text': ('Your hips are widening for the baby, and the new curves suit you.',
                  '身體正在為寶寶騰出空間，新的曲線其實挺好看。'),
}
