""" Team radio: what drivers (and your race engineers) say when things happen.
Rated M for language, with nods to racing movies, games, and famous F1 radio moments. """

import random
from collections import deque

# ---------------------------------------------------------------------------
# Single lines, by situation, each with the speaker's mood.
# Fields: {name} speaker, {rival}, {victim}, {places}, {place}
# ---------------------------------------------------------------------------

LINES = {
    "crash": [
        ("angry", "WHAT THE FUCK WAS THAT?! Somebody check the track for oil, I swear to god."),
        ("funny", "I'm fine. The car is not fine. The car is fucking origami."),
        ("angry", "Who the hell parked a wall there?"),
        ("angry", "Shit, shit, shit. Tell the sponsors I said sorry."),
        ("angry", "{rival} turned in on me like I wasn't even there. Absolute clown."),
        ("funny", "Box? Box WHAT? There's nothing left to box, mate."),
        ("funny", "Well. That's going on the blooper reel."),
        ("funny", "I need a new car and possibly a new therapist."),
        ("angry", "Steering's gone, pride's gone, front wing's in the fucking grandstand."),
        ("funny", "Houston, we have a problem. A big one. Made of carbon fiber."),
        ("funny", "I've fallen and I can't get up. Neither can the car."),
        ("angry", "That's it, I'm going full Tokyo Drift on whoever did that."),
        ("funny", "Aaand that's my weekend done. Who wants to go get wasted?"),
        ("funny", "Somebody tell the team I'm alive. Tell the car I'm sorry."),
        ("funny", "I hit the wall so hard I saw my ancestors. They said brake earlier."),
        ("angry", "That wall came out of nowhere! It's been there since 1959? Well, it MOVED."),
        ("angry", "Fuck my life. Fuck this track. Fuck that wall specifically."),
        ("angry", "I'm suing. I don't know who yet. Somebody."),
        ("funny", "Can I respawn? Is there a respawn? Please say there's a respawn."),
        ("funny", "Insurance is gonna love this one."),
        ("funny", "Okay, new strategy: we're a convertible now."),
        ("funny", "Wasted. ...yep. Definitely wasted."),
        ("funny", "Ah shit, here we go again."),
        ("funny", "That's it. I'm taking up golf."),
        ("angry", "Tell {rival} I'll find them in the paddock. And then hug them. Really, really hard."),
    ],
    "crash_reaction": [
        ("cocky", "Ha! Saw that coming from three laps back."),
        ("cocky", "Yellow flag? More like a free bloody gift. Love it."),
        ("cocky", "Somebody tell {victim} the brake is the pedal on the left."),
        ("funny", "And that, kids, is why you don't drive angry."),
        ("funny", "Did {victim} just park it in the wall? Bold strategy."),
        ("cocky", "One less idiot to pass. Thank you, {victim}."),
        ("funny", "{victim} just went full Tokyo Drift. Into a wall."),
        ("funny", "That's gonna be a meme. Somebody clip it."),
        ("cocky", "Rubbin's racin', {victim}. Wall-kissing isn't."),
        ("funny", "LMAO. Sorry. Not sorry."),
        ("funny", "Pour one out for {victim}'s car. Actually don't, it's already on fire."),
        ("funny", "Did anyone get that on camera? Asking for my Instagram."),
        ("cocky", "{victim} found the wall. Congrats, it was looking for you."),
        ("cocky", "That's karma, {victim}. Karma drives a concrete barrier."),
        ("funny", "Rest in pieces, {victim}. Literally pieces."),
        ("funny", "Bro thought the wall was a DRS zone."),
        ("cocky", "Christmas came early. Thanks for the yellow, {victim}."),
        ("funny", "{victim} just speedran the crash, any percent."),
        ("funny", "Somebody give {victim} a participation trophy and a map."),
        ("funny", "Wasted. Not me. {victim}. Hahaha."),
    ],
    "blew a tire": [
        ("angry", "Tire's gone! TIRE'S GONE! Who the fuck was watching the wear?"),
        ("funny", "That's not a tire anymore, that's confetti."),
        ("angry", "I told you it was going off! I fucking told you!"),
        ("angry", "Rubber everywhere. Brilliant. Absolutely brilliant, guys."),
        ("angry", "Left rear just exploded. LIKE A FUCKING GRENADE."),
        ("funny", "We're on three wheels and a prayer, guys."),
        ("angry", "Whose genius idea was it to run these tires for a hundred years?"),
        ("funny", "I'm sparking like a Fourth of July parade over here."),
    ],
    "ran out of fuel": [
        ("angry", "Fuel? OUT of fuel? Are you shitting me?"),
        ("angry", "We ran dry. On a racetrack. Genius strategy, geniuses."),
        ("funny", "I'm coasting. I'm literally coasting. Somebody's getting fired."),
        ("funny", "Car's thirsty and so am I. Neither of us is happy."),
        ("funny", "Tank's empty. Like my bank account. Like my soul."),
        ("funny", "Engine just coughed and died. Sounded like my uncle at Thanksgiving."),
        ("angry", "Fuel saving, they said. Not THAT much fuel saving, dumbasses!"),
    ],
    "new_leader": [
        ("cocky", "P1, baby. Get used to the view of my gearbox, boys."),
        ("cocky", "Leading the race and I haven't even tried yet."),
        ("cocky", "Tell {rival} the race is that way. Past my exhaust."),
        ("cocky", "Front of the field. Where I fucking belong."),
        ("cocky", "Clean air, baby. Smells like winning."),
        ("cocky", "If you ain't first, you're last. Guess who's first."),
        ("cocky", "I'm the king of the world!"),
        ("funny", "Leading the race. Mom, get the camera."),
        ("cocky", "Who's the daddy now? Exactly."),
        ("cocky", "Out of my way, peasants. Oh wait. There's nobody in my way."),
        ("cocky", "Front of the pack. The air's cleaner and the vibes are immaculate."),
        ("cocky", "Mission passed. Respect plus."),
    ],
    "lost_lead": [
        ("angry", "He dive-bombed me! That's a dick move and he knows it."),
        ("angry", "Fine. Let {rival} lead. I'll eat them alive in the last stint."),
        ("angry", "Can someone tell {rival} this isn't bumper cars?"),
        ("angry", "Lost the lead. Don't talk to me. Seriously, don't."),
        ("angry", "Leave me alone, I know what I'm doing. ...I did NOT know what I was doing."),
        ("angry", "If you ain't first you're last, and I'm not first. FUCK."),
        ("angry", "{rival}?! {rival} passed me? I want a fucking recount."),
        ("funny", "Whatever. Leading is overrated. ...it's not, I'm lying."),
        ("angry", "That's a cheap move, {rival}. Cheap like your haircut."),
        ("angry", "I had one job. ONE JOB."),
        ("angry", "Tell {rival} I've got a long memory and a short temper."),
    ],
    "fastest_lap": [
        ("cocky", "Purple sector, purple lap, purple everything. You're welcome."),
        ("cocky", "Fastest lap. Frame it. Hang it in the garage."),
        ("cocky", "Did that feel quick? Because that felt fucking quick."),
        ("cocky", "Check the timing screen, boys. Read it and weep."),
        ("cocky", "I am speed."),
        ("cocky", "Ka-chow. Fastest lap, bitches."),
        ("cocky", "I feel the need. The need for speed. And I fucking have it."),
        ("cocky", "Fastest lap. And I was barely trying. Barely."),
        ("funny", "That lap was so fast it went back in time."),
        ("cocky", "Write my name on the purple screen, bitches."),
        ("funny", "Fastest lap, baby. Somebody sponsor me already."),
    ],
    "player_pit": [
        ("calm", "Boxing. Make it quick, lads, I've got people to beat."),
        ("funny", "In the pits. If that stop's slow I'm walking home."),
        ("funny", "Fresh rubber, please, and a coffee. Black, like my soul."),
        ("calm", "Box box. Don't fuck up the left rear this time."),
        ("funny", "Box box. Make it a pit stop, not a Fast & Furious sequel."),
        ("funny", "Coming in hot. Like, actually hot. The brakes are on fire."),
        ("angry", "Pitting. Two-second stop or I'm firing everybody."),
    ],
    "ai_pit": [
        ("calm", "Pitting. Don't screw up the left rear again."),
        ("funny", "Coming in. Fuel, tires, and somebody calm me down."),
        ("calm", "Box this lap. And tell {rival} I'm coming back for them."),
        ("funny", "We are checking. We are still checking. Just box me."),
        ("angry", "Pitting. Last stop was slower than my grandma. Fix it."),
        ("funny", "In this lap. Somebody wake up the tire guys."),
    ],
    "big_loss": [
        ("angry", "Where did they all come from?! I'm going backwards like a shopping cart."),
        ("angry", "That's {places} places gone. {places}! Somebody fix this fucking car."),
        ("angry", "I'm getting passed by everyone and their grandma out here."),
        ("angry", "GP2 engine! GP2! I'm getting eaten alive out here."),
        ("angry", "Did everybody else get a turbo? Because I didn't get a fucking turbo."),
        ("angry", "{places} places. I'm screaming into my helmet right now. Can you hear it?"),
        ("funny", "This car's got the pace of a shopping cart with three wheels."),
    ],
    "big_gain": [
        ("cocky", "{places} cars in one lap. Somebody call the highlights team."),
        ("cocky", "Slicing through these clowns like butter."),
        ("cocky", "Moving up. Nobody's got anything for me today."),
        ("cocky", "Shake and bake! {places} places, baby!"),
        ("cocky", "Smooth operator. Smooooth operator."),
        ("cocky", "Passing people like they owe me money."),
        ("funny", "Who's driving these other cars, their dads?"),
        ("cocky", "Clear the road, I'm coming through like a wrecking ball."),
    ],
    "final_laps": [
        ("calm", "Ten laps to go. Nobody fucking breathe."),
        ("angry", "Final laps. If anyone touches me I'm going to cry and then kill them."),
        ("cocky", "Bring it home. Bring it HOME."),
        ("cocky", "Last few laps, baby. Time to make some enemies."),
        ("angry", "Tires are dead, I'm dead, let's fucking finish this."),
        ("funny", "Final stint. Leave it all on the track. Except the car. Bring the car back."),
        ("funny", "How many laps left? Don't tell me. Okay tell me. No don't."),
    ],
    "rain": [
        ("funny", "Rain? I'm on slicks and good vibes."),
        ("funny", "It's raining so hard I can see fish in my visor."),
        ("funny", "Wet track, dry humor. Let's go."),
        ("angry", "Who ordered rain? I'm asking who the fuck ordered rain."),
        ("funny", "I can't see shit. I'm driving on memory and spite."),
        ("angry", "There's a fucking river in turn one. A river. With a current."),
        ("funny", "Box for a snorkel. I'm serious. Box for a snorkel."),
        ("cocky", "Rain's where legends are made. Watch me become one."),
        ("funny", "Aquaplaned so hard I'm legally a boat now."),
    ],
    "safety_car": [
        ("funny", "Safety car's out. Finally, a lap where nobody's trying to kill me."),
        ("angry", "Safety car? I had a twelve-second lead! Twelve! Gone!"),
        ("cocky", "Bunch 'em up. Restart's where I eat."),
        ("funny", "Following the safety car like a duckling. Quack."),
        ("angry", "Who binned it? Tell me who binned it so I can send a fruit basket. With a brick in it."),
        ("funny", "Keep the tires warm, they said. Weaving like I'm drunk, officer."),
        ("cocky", "Free pit stop, baby. Box this lap, we're stealing this race."),
    ],
    "storm": [
        ("angry", "Lightning just hit the grandstand. Are we seriously still racing?"),
        ("funny", "If I get struck by lightning, tell my mom I was leading."),
        ("funny", "Thunder's louder than my engine. I feel disrespected."),
        ("angry", "Something just bounced off my helmet. Ice? Is the sky throwing ice at me?"),
        ("cocky", "Storm's got nothing on me. I am the storm. {rival} is the drizzle."),
        ("funny", "Wind just moved me half a lane. I didn't authorize that."),
        ("angry", "I can't see the car in front, I can't see the track, I can see Jesus though."),
        ("funny", "Is this a race or a disaster movie? Who's the director? I want a word."),
    ],
    "snow": [
        ("funny", "It's snowing. On a race track. Somebody check the calendar."),
        ("angry", "Zero grip. Zero. I'm driving a fucking hockey puck."),
        ("funny", "Can I get a sled? I'd be faster on a sled."),
        ("cocky", "Ice racing, baby. Grew up on this. Lie, but it sounds good."),
        ("funny", "My tires are cold, my hands are cold, my heart is cold. Nothing new."),
        ("angry", "{rival} just did a 360 in front of me and somehow kept going. Fuck physics."),
        ("funny", "Visibility's gone. I'm following the snowplow. Is that the safety car?"),
    ],
    "fog": [
        ("funny", "Fog's so thick I'm overtaking ghosts."),
        ("angry", "I can't see the braking board. I can't see the corner. Where's the fucking corner?"),
        ("funny", "Driving by sound now. Like a bat. A fast, scared bat."),
        ("cocky", "Can't see me in the fog? Neither can the stewards."),
        ("funny", "Someone's tail lights just vanished. Either they pitted or they're in Narnia."),
        ("angry", "{rival} came out of the fog like a horror movie. I almost shit."),
    ],
    "sand": [
        ("funny", "There's sand in my helmet, my gloves, my soul."),
        ("angry", "Can't breathe, can't see, eating half the desert. Love this for me."),
        ("funny", "Is this a race or a Mad Max audition?"),
        ("cocky", "Sandstorm? I'll make it a sand-norm. Keep pushing."),
        ("angry", "Tires are getting sandblasted to shit. Box soon or I'm on rims."),
        ("funny", "If a camel passes me, I'm retiring."),
    ],
    "heat": [
        ("angry", "It's a thousand degrees in here. My seat is cooking me like a fucking panini."),
        ("funny", "Track's so hot the tires are melting into soup."),
        ("funny", "Drink bottle's boiling. I'm drinking tea now. Hot tea. In hell."),
        ("cocky", "Heat doesn't bother me. I'm cold-blooded."),
        ("angry", "Tires are overheating every lap. This is a sauna with a steering wheel."),
        ("funny", "If I pass out, just know I was faster than {rival} at the time."),
    ],
    "night": [
        ("funny", "Who turned off the sun? I want to speak to the manager of the sun."),
        ("angry", "Can't see shit out here. These floodlights are lit like a dentist's office."),
        ("funny", "Night race, baby. Feels like a GTA mission. Where's my wanted level?"),
        ("cocky", "I drive better in the dark. Fewer people watching me be this good."),
        ("funny", "It's past my bedtime and {rival} is still in my mirrors. Nightmare."),
        ("funny", "Neon lights, night race, zero sleep. Living the dream."),
    ],
    "finish_win": [
        ("cocky", "WE WON! WE FUCKING WON! Drinks are on me! ...expense it to the team."),
        ("cocky", "Victory, baby! Somebody call my mom! And my ex! Especially my ex!"),
        ("funny", "Checkered flag. Champagne. Cake. In that order."),
        ("cocky", "That's how it's done. Write it in the history books. Spell my name right."),
        ("funny", "First place! I'm crying. Don't look at me. Look at the trophy."),
        ("cocky", "Mission passed. Respect plus plus plus."),
        # Road Rash trash talk
        ("cocky", "Eat my dust, weekend warriors. Go home and practice on your lawnmowers."),
        ("cocky", "Should've stayed home and watched me on TV like everybody else."),
        ("cocky", "Y'all drive like my grandma. And my grandma's been dead since 2009."),
        ("cocky", "Line up, losers. Kiss the bumper on your way out."),
        # Main-character ego
        ("cocky", "Greatest driver of all time. Of ALL time. Including the dead ones."),
        ("cocky", "I don't even drive. The car just respects me."),
        ("cocky", "I'd like to thank me. Me, myself, and also me."),
        ("cocky", "Name a better driver. You can't. Exactly."),
        ("cocky", "I'm not a racer. I'm a lifestyle."),
        ("cocky", "I'm so fast I lapped my own shadow. Twice."),
        ("funny", "First I won the race. Next I'm buying the track. Then the moon."),
        ("funny", "I want to thank my tires, my fuel, and the voices in my head. Especially the voices."),
        ("funny", "Pizza party at my place. Nobody's invited."),
        ("cocky", "They said I couldn't do it. They were wrong. They're always wrong. I'm always right."),
        # GTA energy
        ("cocky", "Wasted? Nah. WINNING. Five-star wanted level and I don't care."),
        ("funny", "Ah shit, here we go again. Another trophy. Where do I even put these?"),
        ("cocky", "All you had to do was follow the damn leader. And the leader was me."),
        # Said for real (or close to it) by real racers, and a few from racing films and TV
        ("cocky", "Not bad for a number two driver."),                                   # Mark Webber, Silverstone 2010
        ("angry", "To whom it may concern: fuck you."),                                  # Valtteri Bottas, Australia 2019
        ("calm", "Simply lovely."),                                                      # Max Verstappen, after plenty of wins
        ("calm", "Leave me alone, I know what I'm doing."),                              # Kimi Räikkönen, Abu Dhabi 2012
        ("funny", "Sorry I'm late to the podium. I was having a shit."),                 # Kimi Räikkönen, Brazil 2006
        ("calm", "Bwoah. It was okay."),                                                 # Kimi Räikkönen, every interview
        ("funny", "Smoooooth operatoooor! Smooth operatoooor!"),                         # Carlos Sainz, singing on the radio
        ("funny", "Grazie ragazzi! Grazie mille! Forza, forza, forza!"),                 # Vettel and Leclerc, winning in red
        ("cocky", "Get in there! GET IN THERE!"),                                        # Lewis Hamilton
        ("cocky", "Still I rise."),                                                      # Lewis Hamilton
        ("funny", "Bono, my tires are gone. Didn't matter. Get in there!"),              # Lewis Hamilton to his engineer
        ("cocky", "Hammer time? It's been hammer time all race."),                       # Hamilton's engineer's call
        ("angry", "Here's a message for race control: fuck off. Respectfully. I won."),  # Sebastian Vettel, Mexico 2016
        ("cocky", "Hey {rival}? Suck my balls, honey."),                                 # Kevin Magnussen, Hungary 2017
        ("cocky", "Multi 21? Never heard of her."),                                      # Vettel ignoring team orders, Malaysia 2013
        ("cocky", "Valtteri, it's James? Don't know him. Didn't listen. Won."),          # Bottas's team orders, 2018
        ("funny", "GP2 engine? Not today. Today it's a fucking rocket."),                # Fernando Alonso, Suzuka 2015
        ("cocky", "It was always El Plan."),                                             # Fernando Alonso, 2023
        ("funny", "I am stupid? I am STUPID fast."),                                     # Charles Leclerc, Baku 2019
        ("cocky", "If you no longer go for a gap that exists, you are no longer a racing driver."),  # Ayrton Senna, 1990
        ("cocky", "I am not designed to come second or third. I am designed to win."),  # Ayrton Senna
        ("cocky", "If everything seems under control, you're just not going fast enough."),  # Mario Andretti
        ("cocky", "Second place is just the first loser."),                              # Dale Earnhardt
        ("funny", "Twenty years! Can you believe it?!"),                                 # Dale Earnhardt, Daytona 500 1998
        ("funny", "Boogity, boogity, boogity! That's how we go racin', boys!"),          # Darrell Waltrip
        ("funny", "I played a lot of NASCAR 2005 on the GameCube growing up. Paid off."),  # Ross Chastain, Martinsville 2022
        ("cocky", "Sex. Breakfast of champions."),                                       # the patch on James Hunt's overalls
        ("funny", "Somebody pass me a shoe. It's shoey time."),                          # Daniel Ricciardo's podium shoey
        ("funny", "Guenther! We don't look like a bunch of wankers today!"),             # Guenther Steiner
        ("funny", "POWEEEEERRRRR!"),                                                     # Jeremy Clarkson
        ("funny", "I'm not sure what to do with my hands."),                             # Ricky Bobby, Talladega Nights
        ("calm", "There's a point at 7,000 RPM where everything fades. I live there now."),  # Ken Miles, Ford v Ferrari
        ("calm", "Racing is life. Anything before or after is just waiting."),           # Steve McQueen, Le Mans
        ("cocky", "Number one. Finger up. Everybody look at the finger."),               # Sebastian Vettel's finger
        # Unhinged
        ("cocky", "I'm not saying I'm God. I'm saying nobody's ever seen us in the same room."),
        ("cocky", "Somebody get me a mirror. I need to look at a winner."),
        ("cocky", "Put my face on the money. All of it. The coins too."),
        ("funny", "Tell the scientists I broke physics. They'll want to know."),
        ("cocky", "I want a parade. I want a national holiday. I want a statue a little taller than me."),
        ("cocky", "Rename the track after me. Rename the town. Rename the planet, honestly."),
        ("funny", "Mom, I'm on TV! Change it back, I'm on TV!"),
        ("funny", "If anyone needs me I'll be in the champagne. Not near it. In it."),
        ("funny", "I'm sleeping with this trophy tonight. Don't make it weird."),
        ("funny", "Somebody tell my high school guidance counselor to suck it."),
        ("funny", "My driving test examiner failed me twice. Look at me now, Gary."),
        ("cocky", "They're making a movie about this. I want to be played by me."),
        ("cocky", "I didn't win the race. The race lost to me. Big difference."),
        ("funny", "I'm gonna celebrate like a responsible adult. Kidding. I'm setting something on fire."),
        ("funny", "Happiest day of my life. Sorry, wedding day. You had a good run."),
        ("funny", "My therapist is gonna be so proud. Or so concerned. Probably both."),
        ("funny", "I think I left a kidney in turn three. Worth it."),
        ("funny", "Can't feel my hands, my neck's gone, I think I'm deaf. Best day ever."),
        ("funny", "I peed in the seat around lap 140. Not ashamed. Winners pee where they want."),
        ("funny", "AAAAAAAAAAAAAH! Sorry. That's all I've got. AAAAAAAAAAH!"),
        ("funny", "Is this a dream? Don't pinch me. If I'm dreaming I'm not waking up."),
        ("cocky", "Somebody call NASA. I was flying out there."),
        ("cocky", "That wasn't a race, that was a TED talk on how to be fast."),
        ("cocky", "I'm running for president. Platform: more racing, less losing."),
        ("cocky", "I want the trophy in gold. Not gold-colored. GOLD."),
        ("funny", "I'm not crying. The visor's leaking."),
        ("funny", "I'm hugging everyone. Mechanics, marshals, the guy selling hot dogs. Everyone."),
        ("funny", "Cancel my dentist. Cancel everything. I'm partying until next season."),
        ("funny", "Pit crew, you beautiful lunatics, I love every one of you. Except Kevin. Kevin knows why."),
        ("funny", "Engineer, I owe you a beer. I owe you a brewery."),
        ("cocky", "Donate my body to science. They need to study this."),
        ("funny", "Chat, did you see that? Clip it. Clip ALL of it."),
        ("cocky", "That's a W. That's a massive W. That's every W in the alphabet."),
        ("cocky", "Skill issue. Everybody else had a skill issue."),
        ("cocky", "GG. No re. EZ."),
        ("cocky", "I'm him. I've always been him. Ask anybody. Ask {rival}."),
        ("funny", "Get the champagne. Get the confetti. Get the fireworks. Get a tiger. I want a tiger."),
        ("funny", "{track}, I love you. I'm buying a house in the infield. Don't care if there isn't one."),
        ("funny", "My firstborn's gonna be called {track}. Boy or girl. Doesn't matter."),
        ("funny", "I kissed the finish line. Tasted like rubber and victory. Ten out of ten."),
        ("funny", "Can we go again? Let's go again. Everybody back out. Not you, {rival}."),
        ("cocky", "I could've won that blindfolded. Next time I'm doing it blindfolded."),
        ("funny", "This one's for my dog, who doesn't know what racing is but believes in me."),
        ("funny", "To my cat: I know you don't care. I won anyway."),
        ("funny", "Goodnight, everybody! I'm here all season! Tip your mechanics!"),
        ("cocky", "I'm the final boss and none of you had the cheat codes."),
        ("cocky", "Game over, man. Game over. For you. I'm on New Game Plus."),
        ("cocky", "Achievement unlocked: humiliate the entire grid."),
        ("cocky", "Speedrun complete. World record. Unverified, but trust me."),
        ("funny", "Buying a boat. Naming it Second Place so {rival} has something to look at."),
        ("funny", "Honestly? I peaked. It's all downhill from here. Wheeeee."),
        ("cocky", "Victory tastes like burnt rubber, warm champagne, and the tears of my enemies."),
        ("funny", "Putting this on my résumé. Under skills: winning."),
        ("funny", "Somebody put this on a T-shirt. Somebody put ME on a T-shirt."),
        ("funny", "First place pays the bills. And the speeding tickets. So many speeding tickets."),
        ("funny", "I'm getting so drunk tonight the trophy's gonna have to drive me home."),
        ("cocky", "I don't need a podium. I need a throne. Somebody upgrade this."),
        ("funny", "I'm gonna be insufferable for weeks. Months. Forever, probably."),
        ("funny", "Somebody thank the wall for not killing me. Lovely wall. Great wall."),
        ("cocky", "{rival}, buddy, pal, friend. You were close. Close doesn't get champagne."),
        ("cocky", "Second is a lovely participation trophy, {rival}. Treasure it."),
        ("cocky", "{rival} stared at my rear wing so long they could draw it from memory."),
        ("funny", "{rival} is gonna need therapy. I'll pay. Out of my winnings. Which are huge."),
        ("cocky", "{rival}, you're a legend. Just not today. Today the legend is me."),
        ("funny", "Don't cry, {rival}. Okay, cry a little. It's good for you."),
        ("cocky", "Rest in peace to everyone's chances. Gone too soon."),
        ("cocky", "They'll teach this race in schools. Mandatory."),
        ("funny", "I'm a menace. A champion menace. Lock up your trophies."),
        ("cocky", "Losers, form an orderly line. Single file. You've had all race to practice."),
        ("funny", "Is the car on fire? Doesn't matter. I won. Somebody grab an extinguisher, though."),
        ("funny", "Somebody tell Hollywood the sequel writes itself."),
        ("cocky", "I'd thank the haters, but they're all still out on track."),
        ("funny", "Ladies and gentlemen, the main character has entered the chat."),
        ("funny", "Cue the music. No, the good one. With the eagle screaming."),
        ("cocky", "Nobody beats me in this lifetime or the next. I checked."),
    ],
    "finish_loss": [
        ("angry", "That's it? That's the race? I demand a rematch."),
        ("angry", "P{place}. Fuck it. We go again next week."),
        ("funny", "I'm going home to eat my feelings. All of them."),
        ("funny", "Not my day. Not my week. Not my year, honestly."),
        ("angry", "Shoutout to the wall, the tires, and {rival}. All three ruined my day."),
        ("funny", "P{place}. Could've been worse. Could've been {rival}."),
    ],
    "chatter": [
        ("funny", "Is it just me or does {rival} brake for absolutely nothing?"),
        ("funny", "My seat is wet. It's sweat. It better be sweat."),
        ("cocky", "Radio check. Yeah, I'm still faster than all of you."),
        ("funny", "Can we turn the AC on? Oh right. No AC. Racing. Fuck."),
        ("funny", "Tell my mom I'm doing great. Don't tell her where I'm running."),
        ("angry", "This car handles like a shopping cart full of bricks."),
        ("funny", "{rival} keeps waving at me in the mirrors. Pretty sure it's the middle finger."),
        ("calm", "How many laps left? Don't answer that. I don't want to know."),
        ("funny", "I had tacos before the race. Big mistake. Huge."),
        ("angry", "{rival} is driving like they stole the car."),
        ("cocky", "I am speed. I eat losers for breakfast."),
        ("cocky", "If you ain't first, you're last. And {rival} is extremely last."),
        ("funny", "Shake and bake, baby!"),
        ("funny", "I live my life one lap at a time. Nothing else matters."),
        ("funny", "Leave me alone, I know what I'm doing."),
        ("angry", "GP2 engine! GP2! Embarrassing. Very embarrassing."),
        ("funny", "We are checking. We are still checking. We'll get back to you never."),
        ("funny", "Highway to the danger zone! ...sorry, wrong radio channel."),
        ("funny", "Rubbin's racin', baby. Tell {rival} I said hi."),
        ("funny", "This ain't Tokyo Drift but I'm drifting anyway."),
        ("funny", "Ka-chow! ...nobody? Tough crowd."),
        ("funny", "Bwoah."),
        ("cocky", "Drive it like you stole it, they said. So I did."),
        ("funny", "Life is a highway and {rival} is a speed bump."),
        ("funny", "Is {rival} driving with their eyes closed? Asking for a friend."),
        ("cocky", "Somebody tell {rival} this is a race, not a Sunday drive to Costco."),
        ("funny", "I just saw a seagull. It was faster than {rival}."),
        ("funny", "I'm bored. Can somebody crash? Not me. Somebody else."),
        ("angry", "Who keeps stealing my yogurt in the motorhome? I know it's {rival}."),
        ("funny", "My playlist just shuffled to a power ballad. Mid-race. Unbelievable."),
        ("funny", "I'd kill for a burrito right now. Like, actually kill."),
        ("cocky", "Hey {rival}, nice car. Shame about the driver."),
        ("funny", "If I win I'm buying a yacht. If I lose I'm buying a bigger yacht. Therapy."),
        ("funny", "Do these laps ever end? Asking for my bladder."),
        ("funny", "Note to self: never eat gas station sushi before a race."),
        ("funny", "Tell the pit crew they're doing great. Tell them I said it sarcastically."),
        ("funny", "I think I just hit a bird. RIP, buddy."),
        ("angry", "Who designed this track, a drunk spider?"),
        ("angry", "I'd flip off {rival} but I need both hands for this shitbox."),
        ("funny", "Mom said I could be anything. I chose violence and left turns."),
        ("funny", "Can we get pizza in the pit lane? Asking for the whole team."),
        ("funny", "My knees hurt, my back hurts, my ego is fine."),
        ("angry", "Is this a race or a funeral procession? Pick it up, people!"),
        ("funny", "{rival} brakes so early I think they're scared of the dark."),
        ("cocky", "I swear {rival} learned to drive on Mario Kart. And lost."),
        ("funny", "Family. That's what this is about. Family and fucking lap times."),
        ("cocky", "Nothing personal, {rival}. Just business. Fast business."),
        ("funny", "Here's Johnny! ...sorry, I've been in this car too long."),
        ("cocky", "Say hello to my little friend: the throttle."),
        ("cocky", "Why so serious, {rival}? It's just a race. That I'm winning."),
        ("cocky", "I'm gonna make {rival} an offer they can't refuse: get out of my way."),
        ("cocky", "Yippee-ki-yay, motherfuckers."),
        ("funny", "You talking to me? You talking to ME? ...oh, box box. Okay."),
        ("funny", "I'll be back. After this pit stop."),
        ("funny", "Wake up, samurai. We have a race to win."),
        ("funny", "Mission passed. Respect plus. ...wait, wrong game."),
        ("funny", "Wasted. ...nope, still alive. Fuck yeah."),
        ("funny", "Ah shit, here we go again."),
        ("angry", "All we had to do was follow the damn racing line!"),
        ("funny", "Two-star wanted level. Totally worth it."),
    ],
}

# ---------------------------------------------------------------------------
# The winner's words for a particular kind of win (see winner_line).
# Fields: {rival} the runner-up, {margin} the winning gap in seconds, {track}.
# ---------------------------------------------------------------------------

WIN_MOMENTS = {
    "photo": [   # won by a whisker
        ("funny", "By {margin} seconds! I've had sneezes longer than that!"),
        ("cocky", "Photo finish? Print it. Frame it. Hang it in the Louvre."),
        ("funny", "{margin} seconds. That's not a gap, that's a hair. I won by a hair. My hair."),
        ("funny", "I leaned forward in the seat for that. Like that does anything. It did something."),
        ("funny", "Check the photo. Check it twice. Then give me the trophy."),
        ("funny", "If I'd blinked I'd be second. Good thing I haven't blinked since lap 200."),
        ("funny", "My heart rate's like 400. Is that normal? Check after the champagne."),
        ("cocky", "Sorry {rival}. I'd say it was close, but that'd be rubbing it in. It was SO close."),
        ("funny", "Won by a nose. My nose. It's a great nose."),
        ("funny", "Did I win? Tell me I won. Don't say it if it's not true. SAY IT."),
        ("funny", "Nail-biter? I ate my whole hand."),
        ("angry", "{margin} seconds! I'm gonna throw up! Out of joy! Mostly joy!"),
    ],
    "runaway": [   # won by a mile
        ("cocky", "Where is everybody? Hello? Was this a race or a time trial?"),
        ("funny", "{margin} seconds clear. I made a sandwich on the last lap."),
        ("funny", "Got so bored out front I started naming the clouds."),
        ("funny", "Been alone so long I started talking to the car. The car says hi."),
        ("cocky", "Was there anyone else in this race? Didn't see them."),
        ("cocky", "Could've stopped for a coffee and still won."),
        ("cocky", "{rival}, if you're out there somewhere: it's over. You can stop now."),
        ("cocky", "Total domination. Like a nature documentary, and I'm the lion."),
        ("cocky", "Not even close. Not even the same zip code."),
        ("cocky", "{margin} seconds. I could've done a lap backwards and waved."),
    ],
    "last_lap": [   # took the lead on the last lap
        ("cocky", "LAST LAP! LAST CORNER! LAST LAUGH!"),
        ("funny", "Is that Glock?! No! It's ME!"),          # the commentary at Brazil 2008
        ("cocky", "Sorry {rival}, I was in your mirror the whole time. You just didn't look."),
        ("cocky", "You can lead all race. I only need the last lap."),
        ("cocky", "That's a heist. Ocean's Eleven, baby."),
        ("cocky", "Stole it! Grand theft auto! Five stars!"),
        ("funny", "{rival} had it. {rival} had it all race. And then {rival} didn't."),
        ("funny", "Snatched it at the line like a seagull with a french fry."),
        ("funny", "I didn't plan that. I'm telling everyone I planned that."),
        ("cocky", "You snooze, you lose, {rival}. And you snoozed on the last lap."),
    ],
    "safety_car": [   # finished behind the safety car
        ("cocky", "Won behind the safety car. A win's a win. Shut up."),
        ("funny", "Thanks, safety car! Best wingman I've ever had."),
        ("funny", "Cruised home at parade pace and waved to the fans. Very royal."),
        ("cocky", "They'll say it doesn't count under yellow. Look at the trophy. It counts."),
    ],
    "night": [
        ("funny", "Under the lights, baby. This is a music video now."),
        ("cocky", "Night race win. I'm a vampire now. I only come out to win."),
        ("funny", "Midnight, champagne, neon. This is a Drake song."),
        ("funny", "Way past my bedtime and I'm on top of the world. Tuck me in with the trophy."),
        ("funny", "The moon saw that. The moon's a fan now."),
    ],
    "rain": [
        ("cocky", "Rain master! Somebody tell Senna I'm coming for his crown."),
        ("funny", "Who needs a dry track? I'm half fish now."),
        ("cocky", "Rain on my parade? There IS no parade. I'm the parade."),
        ("funny", "Soaked, freezing, and the winner. Two out of three are great."),
        ("funny", "Singing in the rain! I'm singing in the rain! And nobody else is!"),
    ],
    "storm": [
        ("cocky", "Thor tried to stop me. Thor lost."),
        ("funny", "Lightning hit somewhere near turn four. I hit the finish line first."),
        ("cocky", "Won in a storm. Next I'm racing a tornado."),
        ("cocky", "Mother Nature threw everything she had. Missed. Every time."),
        ("cocky", "Name the storm after me. It'll be the second scariest thing out there."),
    ],
    "snow": [
        ("funny", "Snow day! No school! Just winning!"),
        ("funny", "I'm Santa now. Everybody gets second place for Christmas."),
        ("funny", "Let it go! Let it gooooo! The lead? Never."),
        ("funny", "Can't feel my fingers. Can feel the trophy. That's enough."),
    ],
    "fog": [
        ("cocky", "Couldn't see a thing. Didn't need to. I just followed my destiny."),
        ("funny", "Drove the whole race by smell. Smelled like victory."),
        ("cocky", "Out of the fog like a ghost. Boo, motherfuckers."),
        ("funny", "Silent Hill vibes all race. Final boss: me."),
    ],
    "sand": [
        ("funny", "Sand in my teeth, sand in my suit, sand in places I can't say on the radio. Still won."),
        ("cocky", "Lawrence of Arabia who? King of the desert, right here."),
        ("funny", "I'll be finding sand in my ears for a week. Winner's sand."),
    ],
    "heat": [
        ("funny", "Hot? I'm on fire. The seat was literally on fire. And I won."),
        ("funny", "Lost half my body weight in sweat. Gaining it back in champagne."),
        ("funny", "I'm cooked. Medium rare. Seasoned with victory."),
        ("cocky", "Sun's out, guns out, trophy out."),
    ],
}

# The winner's lines used in recent races, so the podium doesn't keep saying the same thing
_recent_wins = deque(maxlen=80)

# ---------------------------------------------------------------------------
# Back-and-forth exchanges. Roles: "a" and "b" are drivers, "eng" is a player's
# race engineer. Fields: {a}, {b} for the two drivers' names.
# ---------------------------------------------------------------------------

EXCHANGES = {
    # a passed b
    "overtake": [
        [("a", "cocky", "See ya, {b}! Wouldn't wanna be ya!"), ("b", "angry", "Enjoy it while it lasts, you smug bastard.")],
        [("b", "angry", "{a} just punted me! Did you see that?!"), ("a", "cocky", "Rubbin's racin', sweetheart. Cry about it.")],
        [("a", "cocky", "Inside line, {b}. Thanks for leaving the door open."), ("b", "angry", "I'm gonna close that door on your fucking face next lap.")],
        [("b", "angry", "That pass was illegal in at least three countries."), ("a", "funny", "Good thing we're not in any of them.")],
        [("a", "cocky", "Mirrors, {b}. Look at them. That's me leaving."), ("b", "angry", "Fuck you and your mirrors."), ("a", "cocky", "Love you too.")],
        [("b", "angry", "{a} drives like they've got a death wish."), ("a", "cocky", "Nah. Just a win wish.")],
        [("a", "funny", "Excuse me, pardon me, coming through."), ("b", "angry", "Excuse THIS, asshole.")],
        [("b", "angry", "Did {a} just brake-check me?!"), ("a", "cocky", "Brake-check? I don't know her.")],
        [("a", "cocky", "That's what you get for sleeping, {b}."), ("b", "angry", "I'm awake now, motherfucker.")],
        [("b", "funny", "Wow, {a}. Classy move. Real classy."), ("a", "cocky", "Class is for school. This is racing.")],
        [("a", "cocky", "Bye, {b}. Say hi to the back of the field for me."), ("b", "angry", "Say hi to my front wing in your gearbox next lap.")],
        [("b", "angry", "{a}, you absolute weapon!"), ("a", "funny", "Thank you! Oh. You meant that as an insult.")],
    ],
    # a is right behind b
    "battle": [
        [("a", "angry", "{b}, you've got one more lap before I put you in the fence."), ("b", "cocky", "You've been saying that for ten laps, buddy.")],
        [("b", "angry", "Get off my fucking gearbox, {a}!"), ("a", "cocky", "Can't. It's comfy back here.")],
        [("a", "funny", "Nice rear wing, {b}. Seen a lot of it lately."), ("b", "cocky", "Get used to it.")],
        [("b", "angry", "{a} is weaving like a drunk at a wedding."), ("a", "angry", "I'm setting up a pass, dumbass.")],
        [("a", "angry", "Move over!"), ("b", "cocky", "Make me."), ("a", "angry", "Oh, I fucking will.")],
        [("b", "funny", "Can I get a restraining order against {a}?"), ("a", "cocky", "Too late. I live in your mirrors now.")],
        [("a", "cocky", "Tick tock, {b}. I'm coming."), ("b", "angry", "Tick tock on these nuts, {a}.")],
        [("b", "angry", "{a}, back the fuck off!"), ("a", "funny", "Back off? I'm not even trying yet.")],
    ],
    # a crashed, b was the car just ahead
    "crash_blame": [
        [("a", "angry", "{b}, you absolute dickhead! You turned right into me!"), ("b", "cocky", "Wasn't me. The wall was there first.")],
        [("a", "angry", "I'm putting you in the wall next time, {b}!"), ("b", "funny", "You already found the wall. You don't need my help.")],
        [("b", "funny", "Oops. My bad. Not really."), ("a", "angry", "I will END you in the paddock.")],
        [("a", "angry", "{b} brake-tested me into the barrier! Penalty! PENALTY!"), ("b", "cocky", "Learn to drive and you won't hit things.")],
        [("a", "angry", "{b}! What the fuck was that?!"), ("b", "funny", "Racing incident, bro."), ("a", "angry", "Racing incident my ASS.")],
    ],
    # a took the lead from b
    "lead_change": [
        [("a", "cocky", "Thanks for warming up P1 for me, {b}."), ("b", "angry", "Enjoy the view. It won't last.")],
        [("b", "angry", "{a}, that was a dive-bomb and you know it!"), ("a", "cocky", "It's called overtaking. Look it up.")],
        [("a", "cocky", "Hey {b}, how's P2? Cozy?"), ("b", "angry", "Go fuck yourself. Respectfully.")],
        [("b", "angry", "Give it back, {a}!"), ("a", "cocky", "Finders keepers, {b}.")],
    ],
    # a is a player car, eng is its engineer
    "pit_talk": [
        [("a", "calm", "Box this lap?"), ("eng", "calm", "Box, box. Pit confirm.")],
        [("eng", "calm", "Box box, box box."), ("a", "funny", "Copy. Have the coffee ready.")],
        [("a", "angry", "How long was that stop?!"), ("eng", "calm", "Three point two."), ("a", "angry", "Three point TWO? My grandma changes tires faster.")],
        [("eng", "funny", "Fresh tires. Try not to kill them in two laps this time."), ("a", "cocky", "No promises.")],
        [("a", "funny", "One more slow stop and I'm changing the tires myself."), ("eng", "calm", "Noted. Please don't.")],
        [("eng", "calm", "Clean stop. Go go go!"), ("a", "cocky", "That's what I'm talking about!")],
    ],
    "strategy_talk": [
        [("eng", "calm", "Plan B. Changing push level."), ("a", "cocky", "Plan B is my favorite plan.")],
        [("eng", "calm", "We need you to manage the tires."), ("a", "angry", "Manage THIS. ...fine. Managing.")],
        [("eng", "calm", "You're clear to push."), ("a", "cocky", "Finally. Let's fucking go.")],
        [("a", "angry", "Why are we changing the plan?!"), ("eng", "calm", "Because the old plan was losing."), ("a", "funny", "Fair.")],
        [("eng", "calm", "Push level change. Trust the numbers."), ("a", "funny", "I trust numbers like I trust {b}. I don't.")],
    ],
    # two drivers near each other start something
    "beef": [
        [("a", "funny", "Hey {b}, your mom called. She wants her driving skills back."), ("b", "angry", "Your mom's in my pit box, dickhead.")],
        [("a", "cocky", "{b}, I've seen faster cars in a parking lot."), ("b", "angry", "I've seen better drivers in a bumper car queue.")],
        [("b", "funny", "Is {a} still in this race? I forgot they existed."), ("a", "angry", "I'm right fucking here!")],
        [("a", "angry", "{b} keeps flashing their lights at me. What is this, road rage simulator?"), ("b", "cocky", "It's called a hint.")],
        [("a", "funny", "Hey {b}, wanna get tacos after this?"), ("b", "funny", "Only if you're paying, loser."), ("a", "funny", "Deal.")],
        [("b", "cocky", "{a}, I'll sign your autograph after the race. On your bumper."), ("a", "angry", "Come closer and I'll sign yours with my front wing.")],
        [("a", "angry", "{b} cut me off in the parking lot this morning. This is personal now."), ("b", "cocky", "Should've parked faster.")],
        [("a", "funny", "{b}, is that a dent or did your car always look that sad?"), ("b", "angry", "That's from your mom's minivan, smartass.")],
    ],
}

# How likely each kind of moment gets a radio call, most important first
CHANCE = {
    "crash": 1.0,
    "penalty": 1.0,
    "crash_blame": 0.45,
    "new_leader": 0.6,
    "lead_change": 0.35,
    "big_loss": 0.6,
    "fastest_lap": 0.5,
    "pit_talk": 0.5,
    "overtake": 0.5,
    "crash_reaction": 0.4,
    "lost_lead": 0.4,
    "strategy_talk": 0.4,
    "player_pit": 0.3,
    "big_gain": 0.4,
    "final_laps": 0.3,
    "battle": 0.3,
    "ai_pit": 0.2,
    "rain": 0.15,
    "safety_car": 0.6,
    "storm": 0.22,
    "snow": 0.22,
    "fog": 0.18,
    "sand": 0.2,
    "heat": 0.18,
    "night": 0.12,
    "beef": 0.18,
    "chatter": 0.25,
}

# How many radio calls a lap can carry is rolled each lap: usually one or two, sometimes
# three or four, and one more when somebody crashed. Never more than MAX_PER_LAP.
CAP_ROLLS = [1, 2, 3, 4]
CAP_WEIGHTS = [25, 40, 22, 13]
MAX_PER_LAP = 5


def messages_this_lap(rng=random, crash=False):
    """
    Rolls how many radio calls this lap can carry (an exchange counts as one call).

    Args:
        rng: Source of randomness (anything with choices), for tests.
        crash (bool): Somebody crashed this lap, so there's more to say.

    Returns:
        int: The limit for this lap, at most MAX_PER_LAP.
    """
    cap = rng.choices(CAP_ROLLS, weights=CAP_WEIGHTS)[0]
    return min(MAX_PER_LAP, cap + (1 if crash else 0))


def _fill(text, fields):
    values = {"name": "", "rival": "that idiot", "victim": "that idiot", "places": "Three",
              "place": "10", "a": "that idiot", "b": "that idiot", "track": "this track", "margin": "0.1"}
    values.update({key: value for key, value in fields.items() if value is not None})
    return text.format(**values)


def radio_line(situation, rng=random, **fields):
    """
    Picks a single radio line for a situation and fills in the names.

    Returns:
        tuple: (mood, text)
    """
    mood, text = rng.choice(LINES[situation])
    return mood, _fill(text, fields)


def winner_line(rng=random, moments=(), **fields):
    """
    Picks what the winner says crossing the line. When the race had something special about
    it (a photo finish, a runaway win, a last-lap pass, the safety car, the night, the
    weather), it's a line about that a little over half the time; otherwise any winner's
    line. Lines from recent races are skipped while there are others left.

    Args:
        rng: Source of randomness, for tests.
        moments (iterable of str): Keys of WIN_MOMENTS that fit this race.
        fields: {rival}, {margin}, {track}, and the like.

    Returns:
        tuple: (mood, text)
    """
    special = [line for moment in moments for line in WIN_MOMENTS.get(moment, [])]
    pool = special if special and rng.random() < 0.55 else LINES["finish_win"]
    fresh = [line for line in pool if line[1] not in _recent_wins] or pool
    mood, text = rng.choice(fresh)
    _recent_wins.append(text)
    return mood, _fill(text, fields)


def radio_exchange(situation, rng=random, **fields):
    """
    Picks a back-and-forth for a situation and fills in the names.

    Returns:
        list of tuple: (role, mood, text) for each line, in order. Role is "a", "b" or "eng".
    """
    return [(role, mood, _fill(text, fields)) for role, mood, text in rng.choice(EXCHANGES[situation])]
