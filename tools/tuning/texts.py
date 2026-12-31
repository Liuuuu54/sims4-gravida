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
    # Dormant bloodlines, named like the game's own "Dormant Wolf".
    'dormant_vampire': ('Dormant Vampire', '休眠中的吸血鬼'),
    'dormant_vampire_text': (
        'Vampire blood runs in this family, but it sleeps. They say it stirs in Forgotten Hollow '
        'on the darkest nights, at the taste of plasma.',
        '家族裡流著吸血鬼的血，只是還在沉睡。聽說在遺忘山谷最黑的夜裡，嚐到血漿的滋味，它就會騷動。'),
    'dormant_witch': ('Dormant Spellcaster', '休眠中的魔法師'),
    'dormant_witch_text': (
        'Magic runs in this family, but it sleeps. They say it stirs in the Magic Realm under a '
        'young, growing moon, when touched by magic.',
        '家族裡流著魔力，只是還在沉睡。聽說新生的月牙漸漸變寬時，在魔法世界裡碰到魔法，它就會騷動。'),
    'dormant_fairy': ('Dormant Fairy', '休眠中的仙子'),
    'dormant_fairy_text': (
        'Fairy essence runs in this family, but it sleeps. They say it stirs under half a moon, '
        'in the waters where the first fairies were born.',
        '家族裡流著仙子本質，只是還在沉睡。聽說在月亮剩一半的夜裡，泡進最早的仙子誕生的那池泉水，它就會騷動。'),
    'dormant_mermaid': ('Dormant Mermaid', '休眠中的人魚'),
    'dormant_mermaid_text': (
        'The sea runs in this family, but it sleeps. They say it stirs in the waves of Sulani, '
        'on nights when the moon is almost round.',
        '家族裡流著大海的血，只是還在沉睡。聽說在月亮將近圓滿的夜裡，投入索拉尼群島的海浪，它就會騷動。'),
    'dormant_alien': ('Dormant Alien', '休眠中的外星人'),
    'dormant_alien_text': (
        'Something in this family is not from this world, but it sleeps. They say it stirs under '
        'the last sliver of moon: in the home world, or here, for one who looks up at the stars '
        'with a glowing stone in hand.',
        '家族裡有一部分不屬於這個世界，只是還在沉睡。聽說在月亮只剩最後一彎的夜裡，回到母星，'
        '或是帶著發亮的石頭仰望星空，它就會騷動。'),
    'awaken_vampire': ('The Blood Stirs', '血脈騷動'),
    'awaken_vampire_text': (
        'No moon, and the taste of plasma will not fade. Something old opens its eyes inside '
        '{0.SimFirstName}. Let it wake, and become a vampire?',
        '沒有月亮，血漿的滋味久久不散。{0.SimFirstName}體內有什麼古老的東西睜開了眼睛。要讓它醒來，成為吸血鬼嗎？'),
    'awaken_witch': ('The Magic Stirs', '魔力騷動'),
    'awaken_witch_text': (
        'The magic does not slip through the fingers of {0.SimFirstName} tonight. It answers. Let '
        'it wake, and become a spellcaster?',
        '今晚，魔法沒有從{0.SimFirstName}的指縫溜走，而是有了回應。要讓它醒來，成為魔法師嗎？'),
    'awaken_fairy': ('The Spring Remembers', '泉水還記得'),
    'awaken_fairy_text': (
        'The water knows {0.SimFirstName}, and something flutters between the shoulder blades. '
        'Let it wake, and become a fairy?',
        '泉水認得{0.SimFirstName}，肩胛骨之間好像有什麼在輕輕拍動。要讓它醒來，成為仙子嗎？'),
    'awaken_mermaid': ('The Tide Calls', '潮水在呼喚'),
    'awaken_mermaid_text': (
        'The waves sound like a voice {0.SimFirstName} has always known. Let it wake, and become '
        'a mermaid?',
        '海浪聽起來，像是{0.SimFirstName}一直都認得的聲音。要讓它醒來，成為人魚嗎？'),
    'awaken_alien': ('The Stars Answer', '星星回應了'),
    'awaken_alien_text': (
        'Someone far away is calling, and for the first time {0.SimFirstName} understands every '
        'word. Let it wake, and become an alien?',
        '遠方有誰在呼喚，而{0.SimFirstName}第一次聽懂了每一個字。要讓它醒來，成為外星人嗎？'),
    'awaken_yes': ('Let It Wake', '讓它醒來'),
    'awaken_no': ('Not Tonight', '今晚先不要'),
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
    'alien_care_text': ('Under the night sky, or near a glowing stone, the little one goes still, as '
                        'if someone were calling from far away.',
                        '在夜空下，或靠近發亮的石頭，小傢伙就靜了下來，好像遠方有誰在呼喚。'),
    'alien_harm': ('Not Used to This World', '寶寶水土不服'),
    'alien_harm_text': ('Germs and fumes hit the little one harder than they should.',
                        '病菌和毒氣，對小傢伙的影響比一般寶寶大得多。'),
    'fairy_care': ('In Full Bloom', '寶寶像花一樣舒展'),
    'fairy_care_text': ('Sunshine, plants, laughter: the little one flutters with joy.',
                        '陽光、植物、笑聲，小傢伙高興得輕輕拍動。'),
    'fairy_harm': ('Wilting', '寶寶蔫了'),
    'fairy_harm_text': ('Dirt, fumes, long faces: the little one droops like a flower without '
                        'water.', '髒亂、毒氣、愁眉苦臉，小傢伙像缺水的花一樣垂了下來。'),
    'vampire_need': ('Something Red, Please', '好想喝點紅紅的'),
    'vampire_need_text': ('No meal fills you for long. The little one is after something else.',
                          '怎麼吃都不頂飽，小傢伙想要的好像不是這個。'),
    'vampire_gift': ('Wide Awake', '越夜越有精神'),
    'vampire_gift_text': ('The darker it gets, the lighter you feel. Someone in there is sharing.',
                          '天越黑，身體越輕。肚子裡有誰在分你力氣。'),
    'vampire_toll': ('Drained', '力氣被吸走了'),
    'vampire_toll_text': ('Your strength seeps away toward your belly. The little one is not well '
                          'and helps itself.', '力氣一點一點流向肚子。小傢伙過得不好，只好自己來拿。'),
    'werewolf_need': ('Restless Blood', '血氣翻騰'),
    'werewolf_need_text': ('You could eat a whole roast, or run until you drop. A good workout or a '
                           'meaty meal would settle it.',
                           '想啃一大塊肉，又想跑到腿軟。好好動一動，或吃頓肉，就會平靜下來。'),
    'werewolf_gift': ('Sharp Instincts', '敏銳的直覺'),
    'werewolf_gift_text': ('Your body knows what to do before you do. Physical skills come '
                           'easier.', '腦袋還沒想，身體就先動了。體能類技能學得更快。'),
    'werewolf_rage': ('Seeing Red', '一肚子火'),
    'werewolf_rage_text': ('It just burst out of you, and the little one kicked along.',
                           '一下子全爆發出來，小傢伙還跟著踢。'),
    'alien_need': ('Far From Home', '莫名地想家'),
    'alien_need_text': ('You miss a place you have never been. A charged gemstone in your '
                        'pocket might ease it.',
                        '好想念一個從沒去過的地方。身上帶著充飽能量的寶石，也許會好一點。'),
    'alien_gift': ('A Quiet Hum', '低低的嗡鳴'),
    'alien_gift_text': ('Something hums inside, and your head is as clear as a cloudless night.',
                        '肚子裡有什麼在低低嗡鳴，腦袋清楚得像沒有雲的夜空。'),
    'alien_toll': ('Low Battery', '像快沒電了'),
    'alien_toll_text': ('The little one is not well and draws on everything near, gemstones first and '
                        'then you.', '小傢伙過得不好，先吸乾身邊的寶石，再來就輪到你。'),
    'fairy_need': ('Oddly Hollow', '心裡空落落的'),
    'fairy_need_text': ('Everything is so even. Somebody in there wants a good laugh, or a good '
                        'cry.', '一切都太平淡了。肚子裡有誰想要一場大笑，或是大哭一場。'),
    'fairy_gloom': ('A Heavy Heart', '心頭沉甸甸'),
    'fairy_gloom_text': ('The little one soaks up every bad mood around you and is almost full. Go '
                         'where people are laughing.',
                         '周圍的壞心情全被小傢伙吸了進去，快裝不下了。去有笑聲的地方走走吧。'),
    'fairy_gift': ('A Lucky Streak', '好事接連發生'),
    'fairy_gift_text': ('Lights turn green and coins turn up. Someone is putting in a good word for '
                        'you.', '走到哪都順，連地上都撿得到錢。好像有誰在替你說好話。'),
    'fairy_toll': ('One of Those Days', '諸事不順'),
    'fairy_toll_text': ('The toast lands butter side down, every time. The little one is out of '
                        'sorts.', '吐司每次都是抹奶油那面著地。小傢伙正在鬧彆扭。'),
    'fairy_overflow': ('Too Much to Hold', '再也裝不下了'),
    'fairy_overflow_text': ('All that borrowed sadness spills out of you at once.',
                            '吸進去的難過，一口氣全湧了出來。'),
    'mermaid_need': ('Parched Skin', '皮膚乾巴巴的'),
    'mermaid_need_text': ('No shower feels long enough. The little one wants to be near water, and '
                          'soon.', '怎麼洗都覺得不夠。小傢伙想碰水，而且越快越好。'),
    'mermaid_gift': ('A Song Inside', '肚子裡有歌聲'),
    'mermaid_gift_text': ('It is very soft, but everyone around you starts to smile.',
                          '聲音很輕很輕，身邊的人卻都跟著微笑起來。'),
    'mermaid_toll': ('A Shrill Note', '刺耳的高音'),
    'mermaid_toll_text': ('The little one is not well, and lets everyone in the room know.',
                          '小傢伙過得不好，而且要讓整個屋子的人都知道。'),
    'mermaid_song': ('What a Lovely Tune', '好好聽的旋律'),
    'mermaid_song_text': ('You cannot tell where it comes from, but you feel lighter.',
                          '說不出是從哪裡傳來的，心情卻輕鬆了起來。'),
    'mermaid_shriek': ('What Is That Noise?', '那是什麼聲音？'),
    'mermaid_shriek_text': ('High, thin and impossible to ignore. Everyone nearby is on edge.',
                            '又尖又細，想不理都不行。附近的人全都煩躁起來。'),
    'witch_need': ('Fingers Tingling', '指尖發麻'),
    'witch_need_text': ('Something wants out. Let it flow into a spell, or lose yourself in making '
                        'something, before it finds its own way.',
                        '有什麼東西想跑出來。施個法，或專心投入創作，讓它有地方去，不然它會自己找出口。'),
    'witch_help': ('Little Helper', '小小幫手'),
    'witch_help_text': ('You looked away for a moment, and there it was: as good as new.',
                        '才一轉頭，壞掉的、髒掉的東西就煥然一新。'),
    'witch_burst': ('Sparks Everywhere', '火花四射'),
    'witch_burst_text': ('It all came out at once. Better check what still works.',
                         '一下子全衝了出來。最好看看家裡還有什麼是好的。'),
    'ghost_gift': ('A Cool Little Bump', '肚子涼涼的'),
    'ghost_gift_text': ('Cool to the touch, and full of life. With company like this, the dark '
                        'holds nothing to be afraid of.',
                        '摸起來涼涼的，小傢伙卻活蹦亂跳。有它作伴，黑漆漆的夜裡也沒什麼好怕。'),
    'ghost_toll': ('Who Touched the Lights?', '誰動了燈？'),
    'ghost_toll_text': ('A sudden chill, and the lamps have a will of their own. The little one is '
                        'very much alive, and wants looking after.',
                        '忽然一陣涼意，燈還自己開開關關。小傢伙好端端的，只是在討人照顧。'),
    'near_loss': ('Something Is Wrong', '不太對勁'),
    'near_loss_text': ('The baby is very weak. If this goes on, you could lose it. Good care can '
                       'still turn it around.',
                       '寶寶非常虛弱，再這樣下去可能保不住。現在好好照顧，還來得及。'),
    'near_labor': ('It Will Not Let Up', '肚子一直發緊，停不下來'),
    'near_labor_text': ('Resting does not stop it. The baby is struggling and may come too soon. '
                        'Good care lowers the risk.',
                        '休息也停不下來。寶寶過得很辛苦，可能會提早出來。好好照顧可以降低風險。'),
    'tight': ('A Passing Tightness', '肚子緊了一下'),
    'tight_text': ('Your belly tightens and lets go again. Just practice. Put your feet up or take '
                   'a bath and it will pass.',
                   '肚子緊了一下，又鬆開了。只是在練習，坐下來休息或泡個澡就會過去。'),
    'tight_strong': ('A Hard Belly', '肚子變得硬硬的'),
    'tight_strong_text': ('Still only practice, but it takes your breath away. Stop and rest, and '
                          'it will ease. Pushing on makes it worse.',
                          '還只是練習，卻讓人喘不過氣。停下來休息就會緩解，硬撐只會更厲害。'),
    'kicks': ('A Little Nudge', '寶寶動了一下'),
    'kicks_text': ('There it is again: hello in there.', '又來了，好像在跟你打招呼。'),
    'kicks_strong': ('Quite a Kick', '寶寶踢得好用力'),
    'kicks_strong_text': ('Strong and full of life. Somebody is doing well in there.',
                          '又有力又有精神，看來在裡面過得很好。'),
    'kicks_weak': ('Barely a Flutter', '寶寶只輕輕動了一下'),
    'kicks_weak_text': ('Softer and rarer than it should be. The little one could use some care.',
                        '比平常輕，也比平常少。小傢伙需要好好照顧。'),
    'kicks_many': ('Quite a Party', '肚子裡好熱鬧'),
    'kicks_many_text': ('A foot here, an elbow there. That cannot all be the same one.',
                        '這邊一腳，那邊一肘，不可能都是同一個吧。'),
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
# Where a mood comes from: what she does now, or the state of the babies.
REASONS = {
    'good meal': ('Eating Well', '吃得好'),
    'sleep': ('a Good Sleep', '睡得安穩'),
    'rest': ('Relaxing', '放鬆身體'),
    'light exercise': ('Light Exercise', '適度運動'),
    'drinking': ('Drinking', '喝酒'),
    'smoking': ('the Bubble Blower', '使用水煙泡泡壺'),
    'caffeine': ('Too Much Caffeine', '咖啡因過量'),
    'poor diet': ('Eating Poorly', '吃得差'),
    'hungry': ('Being Hungry', '肚子餓'),
    'starving': ('Starving', '餓壞了'),
    'exhausted': ('Exhaustion', '累壞了'),
    'strenuous exercise': ('Hard Exercise', '劇烈運動'),
    'heat': ('the Heat', '太熱'),
    'cold': ('the Cold', '太冷'),
    'toxins': ('Toxins', '接觸毒素'),
    'garlic': ('Garlic', '大蒜'),
    'water': ('Being in Water', '待在水裡'),
    'dehydrated': ('Drying Out', '身體缺水'),
    'magic': ('Magic Nearby', '接觸魔法'),
    'wild magic': ('Wild Magic', '魔力失控'),
    'stars': ('the Stars', '接觸星空'),
    'sickness': ('Being Sick', '生病'),
    'nature': ('Nature', '親近大自然'),
    'filth': ('Filth', '環境髒亂'),
    'plasma': ('Plasma', '血漿'),
    'wolfsbane': ('Wolfsbane', '附子草'),
    'meat': ('Eating Meat', '吃肉'),
    'seafood': ('Eating Seafood', '吃海鮮'),
    'sunlight': ('Sunlight', '曬太陽'),
    'night sky': ('the Night Sky', '夜空下'),
    'new moon': ('the New Moon', '新月'),
    'waxing crescent': ('the Waxing Crescent', '眉月'),
    'first quarter': ('the First Quarter Moon', '上弦月'),
    'waxing gibbous': ('the Waxing Gibbous Moon', '盈凸月'),
    'full moon': ('the Full Moon', '滿月'),
    'waning gibbous': ('the Waning Gibbous Moon', '虧凸月'),
    'third quarter': ('the Third Quarter Moon', '下弦月'),
    'waning crescent': ('the Waning Crescent', '殘月'),
    'near_loss': ('a Hard Time in There', '寶寶一直沒被照顧好'),
    'near_labor': ('a Hard Time in There', '寶寶一直沒被照顧好'),
    'overdue': ('Being Well Cared For', '寶寶被照顧得很好'),
    'grief': ('Losing a Baby', '失去寶寶'),
    'chest': ('Pregnancy', '懷孕'),
    'hips': ('Pregnancy', '懷孕'),
    'dairy': ('Dairy', '乳製品'),
    'tight': ('the Body Practicing', '身體在練習'),
    'movement': ('the Little One', '肚子裡的動靜'),
    'quiet night': ('a Quiet Night', '夜深人靜'),
    'moon': ('the Moon Tonight', '今晚的月亮'),
    'nursing': ('Nursing', '哺乳'),
    'no plasma': ('a Strange Thirst', '莫名的渴'),
    'no meat': ('Going Without Meat', '太久沒吃肉'),
    'temper': ('Pent-Up Temper', '憋了一肚子氣'),
    'vampire_gift': ('the Little One', '肚子裡的小傢伙'),
    'vampire_toll': ('a Hard Time in There', '寶寶一直沒被照顧好'),
    'werewolf_gift': ('the Little One', '肚子裡的小傢伙'),
    'no splash': ('Too Long Without Water', '太久沒碰水'),
    'mermaid_gift': ('the Little One', '肚子裡的小傢伙'),
    'mermaid_toll': ('a Hard Time in There', '寶寶一直沒被照顧好'),
    'mermaid_song': ('a Pregnant Belly', '某個孕肚'),
    'mermaid_shriek': ('a Pregnant Belly', '某個孕肚'),
    'creating': ('Being Absorbed in Something', '全神投入'),
    'full of magic': ('Too Much Magic Inside', '體內魔力太滿'),
    'witch_help': ('the Little One', '肚子裡的小傢伙'),
    'chill': ('a Cool Spot Inside', '肚子裡涼涼的一角'),
    'ghost_gift': ('the Little One', '肚子裡的小傢伙'),
    'ghost_toll': ('a Hard Time in There', '寶寶一直沒被照顧好'),
    'crystals': ('a Charged Gemstone', '帶著充能的寶石'),
    'no crystals': ('a Strange Longing', '莫名的思念'),
    'alien_gift': ('the Little One', '肚子裡的小傢伙'),
    'alien_toll': ('a Hard Time in There', '寶寶一直沒被照顧好'),
    'joy': ('Joy All Around', '周圍的好心情'),
    'gloom': ('Gloom All Around', '周圍的壞心情'),
    'no emotions': ('Too Quiet a Day', '日子太平淡'),
    'fairy_gift': ('the Little One', '肚子裡的小傢伙'),
    'fairy_toll': ('a Hard Time in There', '寶寶一直沒被照顧好'),
}
TEXTS.update(('from_' + kind.replace(' ', '_'), ('(From {})'.format(english), '（來自{}）'.format(chinese)))
             for kind, (english, chinese) in REASONS.items())
