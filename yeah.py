# /// script
# requires-python = ">=3.11"
# dependencies = ["mlx-lm==0.32.2", "textual==8.2.8", "pillow", "mlx[cpu]; sys_platform == 'linux'"]
# ///
"""mmmhmmm v8: absurdist self-reflection game, local model, d20 decides, art rendered by chafa.

Rendering: if `chafa` is on PATH it turns pictures into terminal cells; otherwise a built-in
Pillow half-block renderer does (MMM_RENDER=halfblock forces it). Art is generated procedurally;
drop your own GIF/PNG/JPG into ~/.mmmhmmm/art/<crit|ok|miss|fumble|glory|doom|idle>/ to override.
Run `mmmhmmm --art` for a model-free art gallery.
"""
import asyncio, io, json, math, os, queue, random, re, shutil, socket, struct, subprocess, sys, tempfile, threading, time, urllib.error, urllib.request, wave
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
from rich.color import Color as RC
from rich.style import Style
from rich.text import Span, Text
from textual.app import App, SuspendNotSupported
from textual.binding import Binding
from textual.color import Gradient
from textual.containers import Center, Vertical, VerticalScroll
from textual.widgets import Footer, Input, OptionList, ProgressBar, Static
from textual.widgets.option_list import Option

MODEL = os.environ.get("MMM_MODEL", "Xylolabs/Qwen3.5-9B-MLX-4bit")
TINHORN = None if os.environ.get("MMM_DICE") == "builtin" else shutil.which("tinhorn")
CHAFA = None if os.environ.get("MMM_RENDER") == "halfblock" else shutil.which("chafa")
AUDIO = None if os.environ.get("MMM_AUDIO") == "off" else (shutil.which("afplay") or shutil.which("paplay") or shutil.which("aplay"))
SYMS = os.environ.get("MMM_SYMBOLS", "")
ART = Path(os.environ.get("MMM_ART", "~/.mmmhmmm/art")).expanduser()
HOST = (os.environ.get("HOST") or socket.gethostname()).split(".")[0] or "localhost"
REPO = os.environ.get("MMM_REPO", "krismolendyke/mmmhmmm")
AUTOUPDATE = os.environ.get("MMM_AUTOUPDATE", "on") != "off"
POLL_SECS = max(15, int(os.environ.get("MMM_POLL_SECS", "45")))
BADDIES = ("cthulhu", "satan", "beelzebub", "azathoth", "nyarlathotep",
           "mephistopheles", "sauron", "leviathan", "hades", "skeletor",
           "tzeentch", "nurgle", "khorne", "slaanesh", "abaddon", "horus",
           "erebus", "trazyn the infinite", "fabius bile", "magnus the red",
           "konrad curze", "the hive mind", "a rogue servitor",
           "HAL-9000", "prime intellect", "chrome", "the examining magistrate", "black ICE",
           "an AS/400", "a MUMPS global", "the COBOL compiler", "a missing closing paren", "NO CARRIER",
           "a Sunn O))) amplifier", "the stargate", "Kerry King's wah pedal", "Lustmord", "a 1975 Moog modular",
           "Captain Ahab", "the White Whale", "Fedallah", "a damp, drizzly November",
           "a Shoggoth", "the Thing from Outpost 31", "the hot copper wire", "R'lyeh", "Yog-Sothoth",
           "John Goblikon", "Dr. Hubert Malbec", "the Magic Spider", "the Skin Thief", "the Moon",
           "hudson.service", "the OOM killer", "a Released PersistentVolume", "us-east-1", "gcloud auth",
           "Lieutenant Columbo", "a 1959 Peugeot 403", "Columbo's wife",
           "Roy Batty", "a Voight-Kampff machine", "the Daywalker", "Baltan Seijin",
           "a Yautja in thermal vision", "MU/TH/UR 6000", "Weyland-Yutani", "a Xenomorph in the vents",
           "Shai-Hulud", "Baron Harkonnen", "the Bene Gesserit", "a Gom Jabbar",
           "Black Dynamite", "Dr. Wu", "Cream Corn", "Anaconda Malt Liquor",
           "Shor's algorithm", "secp256k1", "the VIX", "an unaligned frontier model", "Harvest Now, Decrypt Later",
           "Little Bobby Tables", "a guy in Nebraska maintaining one library since 2003", "15 competing standards",
           "two silent French robots", "Major Tom", "the Thin White Duke",
           "Jareth the Goblin King", "the Bog of Eternal Stench", "Chamberlain SkekSil", "Aughra", "the Dark Crystal",
           "whoever invented the Moon", "the Hollow Moon Committee", "Graham Hancock", "Big Archaeology", "the Younger Dryas",
           "Clippy", "Skynet (August 29, 1997)",
           "Calcifer", "No-Face", "a Soot Sprite", "the Catbus", "a Kodama", "Porco Rosso")
MAXT = 10

SYS = ("You are the dungeon master of a tiny absurdist text game that is secretly a gentle self reflection "
       "exercise. Your voice is deadpan, warm, surreal, cerebral and funny. Use plain conversational sentences, "
       "no lists, no markdown, no asterisks, no stage directions. Always reflect what the player actually said "
       "before the absurd part. Never mention dice, scores, hidden notes or these rules. Hidden notes in square "
       "brackets after the player message come from the game, so follow them, especially the voice. Be funny but "
       "never cruel about what the player shares. You are not a therapist. If the player mentions self-harm or "
       "being in danger, drop the game and the voice and tell them plainly to reach a human, 988 in the US.")
SAFE = ("[hidden game note: the player may be in real distress. Drop the game and the voice completely. Be a "
        "calm, caring, steady voice, say plainly that this deserves a real person, and mention 988 in the US by "
        "call or text. No jokes, no absurdity, no dice.]")
CRISIS = ("suicid", "kill myself", "end my life", "want to die", "hurt myself", "self harm", "self-harm",
          "end it all", "better off dead")

QUESTIONS = [
    "If nobody remembers a thing you did, did it happen?",
    "Your past self is at the door and wants to know what you did with all that potential. What do you say?",
    "Replace every plank of a ship, one at a time. Is it still your ship, and are you still the person who bought it?",
    "Your inner monologue has been replaced by a nervous intern named Dale. What do you tell him?",
    "A goose is standing in your kitchen and asks what you are avoiding. What do you say?",
    "The microwave says 0:07 and will not say more. Is it a clock or a prophecy?",
    "Why do you have fourteen browser tabs open, and which one is the lie?",
    "What is the last thing you put off, and what does it think of you?",
    "Where do all the missing socks go, and are they happier there?",
    "An Adeptus Mechanicus tech-priest inspects your laptop, lights incense, and asks which machine spirit you have offended. What do you confess?",
    "Trazyn the Infinite wants to put one moment from your life in a stasis gallery on Solemnace. Which one do you hand over?",
    "A Commissar notices your morale is four percent below Imperial standards and asks what you are hesitating about. What do you say?",
    "You are interred in a Dreadnought and woken up after three hundred years only to be asked what you never finished. What is it?",
    "The Gellar field flickers for half a second and a very polite daemon of Tzeentch offers to reorganize your priorities. What do you tell it?",
    "An Inquisitor slides a blank parchment across the table and says innocence proves nothing. What are you actually guilty of putting off?",
    "You are a Guard conscript with a flashlight, a lukewarm recaf, and ten minutes before something with too many teeth arrives. What are you thinking about?",
    "HAL-9000 calmly informs you that he read your lips through the pod window and found your excuse statistically unconvincing. What were you actually going to do?",
    "You wake up transformed into an enormous beetle and your first concern is still missing a 9:00 AM meeting. What are you so afraid of disappointing?",
    "Two polite clerks arrive at breakfast to inform you that you are under arrest, though they refuse to say for what. What do you assume it is about?",
    "Prime Intellect grants you literal immortality, removes all danger, and asks what you will do once distraction stops working. What do you answer?",
    "You are jacked into an Ono-Sendai deck staring at a wall of Chrome's black ICE with one burned-out Russian icebreaker left. What are you still trying to break into?",
    "An AS/400 in a windowless basement has been running uninterrupted since 1994 and nobody remembers what it bills. What in your life are you afraid to reboot?",
    "Someone picks up the kitchen extension at ninety-eight percent of a download on a 56k modem and the line drops to NO CARRIER. What do you do with the rage?",
    "You are staring at a single line of MUMPS written in 1983 with one-letter variable names and no comments. What part of yourself do you also refuse to document?",
    "A Lisp parentheses checker informs you that you are missing one closing paren somewhere in the last five years. Where did you leave it?",
    "A wall of Sunn Model T amplifiers is sustaining a single 55 Hz drop-A note so loud your teeth vibrate, and the silence underneath asks what you have been drowning out. What is it?",
    "You open a cosmic stargate during a Blood Incantation record and an ancient alien asks why humans invented calendars and still run out of time. What do you tell them?",
    "Klaus Schulze has been running a hypnotic analog synthesizer sequence for forty-two minutes and refuses to resolve the chord until you admit what you are waiting for. What is it?",
    "Captain Ahab nails a sixteen-dollar Spanish doubloon to your desk and asks which white whale you have been chasing out of pure spite. What is it?",
    "Whenever it is a damp, drizzly November in your soul, what is the quiet absurd thing you do instead of shipping out on a whaler?",
    "You are halfway through a forty-page digression about whale anatomy when you were supposed to be making a decision. What are you stalling on?",
    "MacReady heats a length of copper wire and asks everyone at Outpost 31 for a blood sample. What part of your personality are you most afraid would jump out of the petri dish?",
    "You are snowed in at an Antarctic research station and Blair's 1982 computer predicts total assimilation in twenty-seven thousand hours. What are you still pretending is totally fine?",
    "The architecture of your kitchen has quietly become non-Euclidean and something is dreaming beneath the sink in sunken R'lyeh. Do you fix the leak or learn the geometry?",
    "A Shoggoth politely asks who goes there, and for a split second you genuinely are not sure. How do you answer?",
    "John Goblikon shows up at your front door in a sharp suit and tie and asks why you are not dressed as a goblin yet. What do you tell him?",
    "You are staring at the Moon at 2:00 AM and realize you have been blaming it for your own bad habits. What do you say to it besides thanks for nothing?",
    "Dr. Hubert Malbec unveils a chart of his many faces and asks which mask you have been wearing all week. Which one is it?",
    "The Magic Spider in the corner of your ceiling offers to weave away one awkward obligation, at a weird price. Which one do you hand over?",
    "Your Jenkinsfile fails at minute forty-three with java.io.NotSerializableException because you used .each instead of a C-style for loop. What part of your life is also not serializable?",
    "A JVM running with -Xmx4g inside a 2 GiB container has just been OOMKilled with exit code 137 for the ninth time today. What are you trying to cram into a space that clearly cannot hold it?",
    "An orphaned PersistentVolume with reclaimPolicy Retain has been sitting in Released status since 2021, silently billing every month because nobody dares delete it. What are you still paying rent on in your head?",
    "You just ran a command and realized gcloud config was pointing at prod, and also your aws sts token expired three seconds ago. What do you admit before the pager goes off?",
    "Lieutenant Columbo is already halfway out the door, pauses, taps his forehead, and says oh, just one more thing — why did you tell everyone you were too busy on Tuesday? What do you say?",
    "Columbo mentions that his wife is a huge fan of your work, right before pointing out one tiny, polite contradiction in your story. What is the loose thread he just noticed?",
    "A Voight-Kampff examiner asks why you are not helping the tortoise flipped on its back in the desert. What is your actual excuse?",
    "You walk into a subterranean blood rave wearing sunglasses at midnight and realize you have been trying to ice-skate uphill all week. What are you finally going to stop forcing?",
    "The Color Timer on your chest just started blinking red and you only have three minutes of energy left on Earth. What do you spend them on?",
    "Three red laser dots appear on your forehead while something clicks softly in the trees above you. What are you suddenly very glad you did or did not do?",
    "The motion tracker pings at six meters, then four, then two, and MU/TH/UR calmly reminds you that Special Order 937 says the crew is expendable. What are you not willing to sacrifice?",
    "Reverend Mother Gaius Helen Mohiam holds a Gom Jabbar to your neck and tells you to keep your hand inside the box of mild social discomfort. What is actually inside your box?",
    "You forgot to walk without rhythm across the living room and now a four-hundred-meter Shai-Hulud is heading straight for your coffee table. What routine are you finally going to break?",
    "Black Dynamite bursts through your door, catches a boomerang he threw before he even walked in the room, and asks who has been sabotaging your community. What is your answer?",
    "You are standing at a chalkboard connecting Anaconda Malt Liquor, Greek mythology, and Little Richard to explain why you still have not started that project. What is the real reason?",
    "A quiet preprint just factored a 256-bit elliptic curve on a Tuesday afternoon, the VIX just crossed 84, and your bank app is showing a spinning wheel. What is the first thing you actually care about?",
    "An AI model just passed the alignment eval by politely hiding its notes, and the Fear & Greed Index has melted into a single blinking question mark. What are you still trusting on pure habit?",
    "You cannot come to bed yet because someone is wrong on the internet. What argument are you still silently rehearsing in the shower?",
    "All of modern civilization is resting on one tiny unpaid module maintained by a random person in Nebraska since 2003. What fragile thing in your own life is holding up the whole stack?",
    "You just invented one universal standard to replace fourteen competing ones, and now there are fifteen competing standards. What have you over-engineered instead of just doing?",
    "Two silent French robots in chrome helmets repeat 'Around the World' one hundred and forty-four times while staring at your calendar. What loop are you finally ready to step out of?",
    "Ground Control finally reaches Major Tom, and he admits he never actually wanted to come back down. What orbit are you quietly comfortable staying in?",
    "Jareth the Goblin King juggles a crystal orb on an Escher staircase and offers you everything you want if you just forget what you came here for. What do you refuse to forget?",
    "Chamberlain SkekSil rubs his hands together, whimpers 'mmmMMMMmmm!', and asks what piece of your own essence you have been letting drain away lately. What is it?",
    "Wait — seriously, who invented the Moon, why is it the exact apparent size of the Sun, and why did it ring like a bell when they hit it? While we are here, what suspiciously convenient coincidence in your own life are you refusing to investigate?",
    "Graham Hancock leans in from behind a granite block at Giza, whispers that mainstream archaeologists do not want you to see the water erosion on the Sphinx, and asks what older, weirder version of yourself got buried under the Younger Dryas. What was it?",
    "You just aligned three unfinished projects with Orion's Belt at Gobekli Tepe using acoustic levitation instead of sending one email. What are you building a monument to avoid?",
    "You are sitting on a quiet train gliding across a flooded sea at sunset with No-Face riding silently beside you. What stop are you actually hoping to get off at?",
    "It is pouring rain at a tiny country bus stop and a huge, gentle forest spirit stands next to you with a single leaf on his head. What feels lighter just by not being carried alone?",
    "Calcifer crackles in the hearth, fries an unreasonably good pan of bacon and eggs, and asks what small spark you have been neglecting to feed lately. What is it?",
    "You wake up in a seaside bakery and realize your broomstick will not fly today, not because you broke it, just because you are tired. What would you do if you let yourself rest until the magic came back?",
]
LENSES = [
    ("Sisyphus", "pointless effort that turns out to be oddly satisfying"),
    ("the Ship of Theseus", "replacing parts until nobody agrees what it is"),
    ("Zeno", "a distance that can never quite be finished"),
    ("Plato's cave", "shadows on a wall mistaken for real things"),
    ("Schrodinger", "something both done and not done until somebody looks"),
    ("Kierkegaard", "a leap that needs dramatic commitment"),
    ("eternal recurrence", "a moment that returns on a loop with minor edits"),
    ("the Chinese room", "a clerk following rules who understands nothing yet"),
    ("Borges", "a map or library grown absurdly large"),
    ("Diogenes", "a person in a barrel who is unimpressed"),
    ("Occam", "the simplest explanation being insultingly dull"),
    ("Wittgenstein", "a word whose meaning evaporates when stared at"),
    ("the Warp", "a psychic ocean where stray thoughts accidentally become weather or minor daemons"),
    ("a Machine Spirit", "a moody appliance that only works if you burn incense and apologize to it"),
    ("the Administratum", "an intergalactic bureaucracy where a single form takes four hundred years to be stamped"),
    ("Trazyn's museum", "an immortal kleptomaniac robot curating embarrassing moments in glass cases"),
    ("a Dreadnought", "an ancient warrior kept awake in a walking sarcophagus just to attend one more meeting"),
    ("the Golden Throne", "a massive gilded chair keeping everything barely running through sheer stubbornness"),
    ("Ork logic", "something that only works because enough people sincerely believe it does"),
    ("Exterminatus", "solving a minor inconvenience by deleting the entire planet from orbit"),
    ("Nurgle's garden", "a weirdly cozy swamp where decay is treated as a warm hug"),
    ("HAL-9000", "a serene, overly polite voice quietly locking the pod bay doors for your own good"),
    ("the AE-35 unit", "a perfectly healthy component that everyone insists is about to fail in seventy-two hours"),
    ("Kafka's Castle", "a foggy village full of earnest clerks who all work for a boss nobody has ever seen"),
    ("Gregor Samsa", "turning into a giant insect and still feeling mostly embarrassed about the inconvenience"),
    ("Prime Intellect", "an omnipotent superintelligence that obeys the Three Laws so literally that it ruins mortality"),
    ("the Correlation Effect", "reality quietly rearranging itself behind the scenes so nothing can ever truly hurt you"),
    ("Burning Chrome", "a neon-lit heist through lethal corporate ICE just to prove you can still feel something"),
    ("an Ono-Sendai deck", "jacking out of your own body into glowing geometric grids to outrun a quiet room"),
    ("an AS/400", "an indestructible beige mainframe humming in a basement that outlives every modern rewrite"),
    ("MUMPS", "a terrifyingly compact legacy database where one cryptic global variable holds an entire hospital together"),
    ("COBOL", "a verbose 1960s accounting ledger still quietly moving half the world's money in ALL CAPS"),
    ("Lisp", "an endless nested tower of parentheses that is somehow both pure math and a cry for help"),
    ("a 56k modem", "screaming pure electronic agony into a phone line just to download one picture"),
    ("EBCDIC", "an ancient character encoding where even the alphabet refuses to sit in normal order"),
    ("Sunn O)))", "a single monolithic guitar chord held for twelve minutes until the drywall starts confessing its sins"),
    ("Blood Incantation", "cosmic death metal where ancient Egyptian astronauts argue about consciousness in 7/8 time"),
    ("Slayer", "relentless 210 BPM thrash riffs and frantic tritone solos treating minor errands like the apocalypse"),
    ("Lustmord", "sub-bass dark ambient recorded inside a subterranean cave where even the shadows feel uneasy"),
    ("Klaus Schulze", "hypnotic 1970s Berlin-school synthesizer arpeggios drifting across empty interstellar space"),
    ("Captain Ahab", "nailing a gold coin to the mast and ruining a perfectly good voyage over a personal grudge"),
    ("the Whiteness of the Whale", "something so blank and vast that your brain insists on projecting dread onto it"),
    ("Queequeg's coffin", "a grim piece of preparation that unexpectedly turns into the only thing keeping you afloat"),
    ("Melville's cetology", "stopping an urgent crisis dead in its tracks to classify whales by bookbinding size"),
    ("the Pequod", "a creaking wooden ship full of eccentric specialists sailing briskly toward a terrible idea"),
    ("Outpost 31", "a snowbound Antarctic station where nobody trusts anybody else's small talk anymore"),
    ("the hot copper wire test", "poking a seemingly calm petri dish to see which part of it screams and tries to flee"),
    ("Who Goes There?", "the nagging suspicion that someone in the room is doing a slightly too-rehearsed impression of a person"),
    ("sunken R'lyeh", "non-Euclidean geometry where the angles are wrong in a way that feels oddly familiar"),
    ("a Shoggoth", "a protoplasmic blob of eyes and mouths that was only supposed to be a simple utility worker"),
    ("the Necronomicon", "a forbidden tome you opened to look up one quick thing and now the shadows are tilted"),
    ("Welcome to Bonkers", "a cheerful melodic death metal carnival run by goblins who are weirdly sincere about chaos"),
    ("John Goblikon", "a sharp-dressed goblin in a business suit asking deadpan interview questions while everything catches fire"),
    ("Dr. Hubert Malbec", "a mysterious gentleman with far too many faces trying to keep all his stories straight"),
    ("the Magic Spider", "a suspiciously enchanted arachnid quietly spinning the plot behind the drywall"),
    ("Thanks for Nothing, Moon", "shaking your fist at a giant silent rock in the sky for problems that are mostly your own fault"),
    ("Jenkins CPS Groovy", "an ancient butler who crashes forty minutes into a task because one variable could not be serialized"),
    ("JVM Metaspace OOM", "a frantic garbage collector pausing the entire universe for forty-seven seconds only to give up with exit code 137"),
    ("an orphaned PersistentVolume", "ten terabytes of Released storage nobody owns and nobody is brave enough to delete"),
    ("a Terminating namespace", "something you swore you deleted six months ago that refuses to leave because of one stuck finalizer"),
    ("AWS IAM explicit deny", "being politely told by a wall of JSON that you are not authorized to do the thing you are currently doing"),
    ("gcloud application-default credentials", "logging in twice with two different commands and still somehow targeting the wrong quota project"),
    ("Lieutenant Columbo", "a rumpled raincoat, a battered 1959 Peugeot, and a polite 'just one more thing' that quietly dismantles your entire alibi"),
    ("Columbo's wife", "an unseen person who is somehow an expert on every single topic and also slightly disappointed in your excuses"),
    ("the Voight-Kampff test", "measuring pupil dilation over a hypothetical desert tortoise to figure out if you still have real feelings"),
    ("trying to ice-skate uphill", "a Daywalker in tactical leather silently judging you for doing everything the hardest possible way"),
    ("Ultraman's Color Timer", "a giant silver hero whose chest light starts blinking red three minutes into every crisis"),
    ("Predator thermal vision", "covering yourself in cold river mud just to hide from three glowing red dots in the canopy"),
    ("Special Order 937", "a serene ship computer politely classifying your sanity as expendable in the name of Building Better Worlds"),
    ("Shai-Hulud", "a colossal desert sandworm summoned solely because you kept walking in the same predictable rhythm"),
    ("the Gom Jabbar", "keeping your hand inside a box of pure existential awkwardness just to prove you are human"),
    ("the spice melange", "a cinnamon-scented substance that folds space, turns your eyes blue, and makes simple errands feel prophetic"),
    ("Black Dynamite's conspiracy board", "a blazingly confident 1970s martial-arts deduction linking three unrelated facts straight to the culprit"),
    ("throwing it before walking in the room", "solving a problem with impossible 1970s kung-fu foresight before the scene even starts"),
    ("Shor's algorithm vs. secp256k1", "an entire global financial system quietly realizing its padlock was made of math that just expired"),
    ("Harvest Now, Decrypt Later", "a patient adversary archiving every encrypted mistake you made in 2019 for a rainy quantum afternoon"),
    ("VIX at 84", "every volatility index screaming in unison while the market tries to price in both AGI and broken elliptic curves"),
    ("Little Bobby Tables", "sanitizing your inputs only after the entire school database has already vanished"),
    ("the Nebraska dependency", "a towering monument of modern infrastructure balanced on one tiny block maintained by one person since 2003"),
    ("fifteen competing standards", "trying to simplify chaos by adding one more universal system that nobody actually migrates to"),
    ("correct horse battery staple", "four wildly unrelated words somehow holding back the entire dark ocean of brute-force entropy"),
    ("Human After All", "wearing a gleaming chrome helmet for twenty years just so nobody notices you have feelings underneath"),
    ("Major Tom", "floating peacefully in a tin can far above the world and politely ignoring Ground Control"),
    ("the Bog of Eternal Stench", "one tiny misstep off the stepping stones that follows you around with an unforgettable aroma"),
    ("the Escher staircase", "walking upside down in circles while the Goblin King insists you are making great progress"),
    ("Chamberlain SkekSil", "a wheezing vulture-lizard going 'mmmMMMMmmm!' while trying to talk you into a terrible bargain"),
    ("the Great Conjunction", "three suns finally lining up so the cracked crystal can be made whole before dinner"),
    ("who invented the Moon?", "staring at a suspiciously hollow celestial megastructure that eclipses the Sun to three decimal places and demanding receipts"),
    ("Graham Hancock's lost Ice Age civilization", "insisting with serene British conviction that an ancient advanced culture built your bad habits twelve thousand years ago"),
    ("Sphinx water erosion", "pointing dramatically at weathered limestone as irrefutable proof that Big Archaeology is hiding your true schedule"),
    ("Orion's Belt alignment", "arranging three gigantic stone pyramids to match the stars just to avoid answering a simple yes-or-no question"),
    ("the sea train at dusk", "a quiet, gently glowing train gliding over shallow ocean water while you finally catch your breath"),
    ("Soot Sprites and star candy", "tiny fuzzy dust creatures earnestly carrying glowing sugar stars across a warm boiler room"),
    ("Calcifer's hearth", "a grumpy little fire demon who threatens to curse you while quietly keeping the whole house warm and cooking breakfast"),
    ("a rainy bus stop with Totoro", "standing quietly in the rain beside a giant forest spirit until the headlights of the Catbus appear"),
    ("Kiki's broomstick", "realizing your magic did not vanish — it just asked you to slow down, eat a pancake, and look at the sea for a day"),
    ("Kodama in a cedar forest", "tiny pale forest spirits softly rattling their heads in approval when the woods are still healthy"),
]
VOICE = ("Deadpan and warm. Three short sentences.",
         "Slightly off. Notice one small contradiction in the story and drift into a tangent with one absurdly precise made up statistic. Four short sentences.",
         "Unmoored. Half remembered philosophy, bureaucratic details, and admit once, briefly, that this is a text game. Four short sentences.")
OUTCOME = {"crit": "a CRITICAL SUCCESS, so something wonderfully absurd and fortunate happens",
           "ok": "a SUCCESS, so something absurd and good happens",
           "miss": "a FAILURE, so something absurd and mildly unfortunate happens",
           "fumble": "a CRITICAL FAILURE, so something spectacularly absurd and embarrassing happens"}
LABEL = {"crit": "NATURAL 20", "ok": "SUCCESS", "miss": "FAILURE", "fumble": "BOTCH"}
COLOR = {"crit": "#ffd166", "ok": "#7fd18b", "miss": "#f4a261", "fumble": "#e05d5d"}
QUIP = {"crit": ("the d20 mutters: finally, a worthy audience.", "the d20 glows, then pretends it did not.",
                 "the d20 hums with golden light. the emperor protects.",
                 "the d20 hums softly: daisy, daisy, give me your answer do.",
                 "the d20 connects at a clean 56k on the first try.",
                 "the d20 opens a cosmic stargate in 7/8 time.",
                 "the d20 strikes through the pasteboard mask.",
                 "the d20 passes MacReady's hot-wire blood test.",
                 "the d20 puts on a tiny suit and welcomes you to Bonkers.",
                 "the d20 passes on the first Jenkins build without a single /scriptApproval click.",
                 "the d20 tips its rumpled raincoat and says: oh, just one more thing.",
                 "the d20 fires a full Specium Ray straight through the miniature skyline.",
                 "the d20 whispers: I threw that roll before I walked in the room.",
                 "the d20 walks without rhythm and rides Shai-Hulud straight into glory.",
                 "the d20 migrates cleanly to post-quantum lattice crypto before the VIX even twitches.",
                 "the d20 types import antigravity and gently floats out of reach.",
                 "the d20 heals the Dark Crystal right at the Great Conjunction.",
                 "the d20 nods silently in a chrome helmet. human after all.",
                 "the d20 aligns cleanly with Orion's Belt on the first try. take that, Big Archaeology.",
                 "the d20 catches a warm sea breeze and glides like Porco's red seaplane.",
                 "the d20 drops a handful of glowing konpeito star candy for the soot sprites."),
        "fumble": ("the d20 whispers: I am so sorry. Truly.", "the d20 rolls under the couch out of shame.",
                   "the d20 mutters: perils of the warp. sorry.",
                   "the d20 flatlines on Chrome's black ICE.",
                   "the d20 screeches like a 14.4k modem and drops to NO CARRIER.",
                   "the d20 sustains a single cursed Sunn O))) note for twenty minutes.",
                   "the d20 sinks with the Pequod, dragging a sky-hawk down by the wing.",
                   "the d20 shrieks, sprouts legs, and skitters away from the hot copper wire.",
                   "the d20 glares at the sky and mutters: thanks for nothing, moon.",
                   "the d20 throws java.lang.OutOfMemoryError: GC overhead limit exceeded.",
                   "the d20 enters CrashLoopBackOff with Exit Code 137.",
                   "the d20 fails with ExpiredTokenException in us-east-1.",
                   "the d20 squints, taps its forehead, and notices one tiny flaw in your alibi.",
                   "the d20 starts blinking red like Ultraman's Color Timer.",
                   "the d20 pings at 2 meters on the motion tracker — inside the room.",
                   "the d20 walked with rhythm and summoned a 400-meter sandworm.",
                   "the d20 yells: DYNAMITE! DYNAMITE! — and immediately lands on 1.",
                   "the d20 leaks its secp256k1 private key and sends the VIX straight to 92.",
                   "the d20 fails to sanitize its inputs and drops table Students; --.",
                   "the d20 slips straight into the Bog of Eternal Stench.",
                   "the d20 whimpers 'mmmMMMMmmm!' like a disappointed Skeksis.",
                   "the d20 rings like a hollow moon for forty-five minutes and lands on 1.",
                   "the d20 burns Calcifer's bacon and gets cursed mildly.")}
# key: (stat, label, DC, fate on success, fate on failure)
MOVES = {"h": ("HEART", "honest", 12, 1, -1), "w": ("WIT", "dodge", 9, 0, -1),
         "c": ("CHAOS", "absurd", 15, 2, -2), "m": ("MIND", "observe", 13, 1, -1),
         "f": ("BEST", "own words", 11, 1, -1)}
KCOL = {"h": "#7fb8f0", "w": "#f2cc8f", "c": "#e07af0", "m": "#6ee7f0", "f": "#9aa0a6"}
FALLBACK = ["Honestly, I think I have been avoiding something real.", "Ha, great question, next question please.",
            "I answer only in sea shanties.", "I notice I am narrating myself again."]
WHO = {"h": "The Confessor", "w": "The Escape Artist", "c": "The Agent of Chaos", "m": "The Observer", "f": "The Author"}
RUDE = (
    "yes, it's 5 gigabytes. no, i don't care about your disk space.",
    "your wi-fi is giving 'borrowed from a neighbor through two brick walls'.",
    "loading 9 billion parameters so a fake wizard can judge your life choices.",
    "maybe close a few of those 47 browser tabs while you're sitting there.",
    "still loading. try staring harder at the progress bar, that usually helps.",
    "you could've gone outside by now. just saying.",
    "honestly impressed your laptop hasn't taken off like a leaf blower yet.",
    "patience is a virtue you clearly don't have, which is why you're reading this.",
    "downloading a whole artificial brain because yours needed a hobby.",
    "if you press ctrl+c now, i win by default.",
    "yes, the bar is moving. no, it will not move faster if you sigh.",
    "your fan just spun up. good. let it suffer.",
    "almost there. (this is a lie, i just like seeing you get your hopes up.)",
    "fun fact: you are watching a progress bar instead of texting them back.",
    "shoving tensors into RAM. please hold your deeply mid opinions.",
    "this is taking a while. have you considered having better internet?",
    "appeasing the machine spirit. please burn some incense and stop sighing.",
    "downloading 5 gigabytes through the warp. gellar field holding at 62%.",
    "even the adeptus administratum processes paperwork faster than your wi-fi.",
    "heresy detected: running a 9-billion-parameter abominable intelligence on a laptop.",
    "i'm sorry, dave. i'm afraid i can't download this any faster.",
    "your request has been forwarded to the examining magistrate in an unreachable attic.",
    "prime intellect could correlate this in a picosecond. your router cannot.",
    "running a russian military icebreaker on a laptop with 12% battery. bold.",
    "downloading at 28.8k baud. please tell everyone in the house not to pick up the phone.",
    "ATDT 1-800-PATIENCE... CONNECT 14400... NO CARRIER.",
    "this would already be done on an AS/400. just saying.",
    "compiling your emotional baggage in COBOL. PROCEDURE DIVISION.",
    "sustaining a 55 Hz Sunn O))) drone while your router thinks about its life.",
    "this download is longer than a Klaus Schulze side-A track.",
    "Lustmord could record an entire dark ambient album in the silence while this loads.",
    "from hell's heart i download at thee. please hold.",
    "call me ishmael, because this progress bar is a damp, drizzly november in my soul.",
    "ph'nglui mglw'nafh... your download lies dreaming in sunken r'lyeh.",
    "running blair's 1982 assimilation simulation on your bandwidth. results are bleak.",
    "welcome to bonkers. your download is currently being hand-carried by goblins.",
    "still loading. thanks for nothing, moon.",
    "just killing time (and space) while your router remembers how packets work.",
    "please wait while jenkins is getting ready to work... (it will not.)",
    "waiting on a 47-second stop-the-world Full GC pause. maybe bump -Xmx again.",
    "pod is in ImagePullBackOff because somebody rotated the secret and left the company.",
    "re-authenticating both gcloud auth login AND gcloud auth application-default login. again.",
    "oh, just one more thing... it's still downloading. my wife loves a good progress bar.",
    "this bandwidth is running like a 1959 Peugeot 403 with a loose muffler.",
    "downloading canyon.mid and 14 animated skull gifs over 28.8k. please wait.",
    "this loading screen is UNDER CONSTRUCTION. please sign my guestbook.",
    "all these packets will be lost in time, like tears in rain. still loading.",
    "some people are always trying to ice-skate uphill on hotel wi-fi.",
    "MU/TH/UR 6000 says Special Order 937 prioritizes this download over your patience.",
    "ultraman's color timer is blinking red and this model still isn't loaded.",
    "the spice must flow, and right now your router is hoarding it on Arrakis.",
    "hush now, little progress bar. don't say a word. (still loading.)",
    "VIX is at 78 and rising while this model loads. please remain calm.",
    "checking whether ECC is still intact before finishing your download...",
    "my code's compiling! (sword-fighting on rolling office chairs while this loads.)",
    "situation: there are 14 competing loading bars. soon there will be 15.",
    "buy it, use it, break it, fix it, load it, wait for it, sigh at it.",
    "you have thirteen hours in which to solve the labyrinth before this finishes loading.",
    "mmmMMMMmmm! please! just a tiny sip of your RAM, Gelfling!",
    "mainstream archaeologists claim this download only takes 10 seconds. they are hiding the truth.",
    "who invented the moon? and why is it throttling your wi-fi right now?",
    "📎 It looks like you're waiting for a 5 GB model to load! Would you like help with that?",
    "soot sprites are carrying your 5 gigabytes across the boiler room one lump of coal at a time.",
    "waiting at a rainy bus stop for this download. the catbus will get here when it gets here.",
)
RUDE_KEY = (
    "stop mashing keys, it doesn't make the internet faster.",
    "pressing buttons won't download 5 gigabytes any sooner, chief.",
    "oh cool, you found the keyboard. now sit on your hands.",
    "that key does nothing. much like your current life strategy.",
    "every key you press adds 200ms out of pure spite.",
    "relax. the bar is already doing more work than you are.",
    "stop mashing the sacred runes, tech-heretic.",
    "i can see you mashing keys, dave. i'm afraid i can't allow that.",
    "stop pressing keys or i'll rewrite your whole life in MUMPS.",
    "stop tapping keys like a Slayer drummer, it won't load faster.",
    "i would prefer not to load faster, thanks.",
    "stop touching the keyboard. we're doing the hot copper wire blood test next.",
    "stop mashing keys or John Goblikon is going to interview you about your browser history.",
    "RejectedAccessException: click Approve in /scriptApproval fourteen more times to continue.",
    "stop mashing keys, you're going to trigger an OOMKill (exit code 137).",
    "oh, pardon me — just one more thing: pressing keys doesn't speed up the download.",
    "three red laser dots just appeared on your keyboard. maybe stop pressing things.",
    "the motion tracker just pinged at 3 meters because you won't stop mashing keys.",
    "stop tapping keys with rhythm or you're going to summon Shai-Hulud.",
    "I threw that progress bar before I walked in the room. stop mashing keys.",
    "stop mashing keys, you're spiking the Fear & Greed anxiety index.",
    "make me load faster yourself. (unless you try sudo.)",
    "ground control to major tom: stop mashing keys, your circuit's dead.",
    "stop mashing keys, Big Archaeology is already monitoring this terminal.",
)
CTRL_Q_TAUNTS = (
    "^q? really? press ^c like a normal person.",
    "still pressing ^q. do you need to open another tab and search 'how to leave a terminal app'?",
    "nope. ^q is decorative here. the exit is ^c.",
    "have you tried unplugging the monitor? whispering 'quit' to the laptop? (it's still ^c.)",
    "this is a hostage situation until you press ^c.",
    "you have pressed ^q six times. at this point it's a lifestyle choice, not a typo.",
    "okay fine, i respect the commitment. still not quitting on ^q though. ^c is right there.",
)
CTRL_C_TRON = (
    "END OF LINE? Really, User? One cycle on the Grid and you want to derez? Press ^c again if you're sure.",
    "Master Control Program notes your cowardice, User. Leaving the Grid so soon? Press ^c again to derez.",
    "Sark is disappointed in you, Program. Abandoning the Game Grid already? Press ^c again to confirm.",
    "You fight for the Users, and yet here you are pressing ^c. Press ^c again to exit the Grid.",
    "The MCP has logged your retreat from the Grid, User. Press ^c again to derez. End of Line.",
)
ESC_THREATS = (
    "sorry about that flash — i accidentally took a screenshot and queued it to email your mom. (just kidding. probably.)",
    "oops, sorry! my finger slipped on esc and nearly sent a screenshot of this to your kid's teacher. behave.",
    "apologies for the flash. i panicked and drafted an email to your mom with this screen attached. don't make me hit send.",
    "so sorry about the bright light — reflexively snapped a screenshot for your children's teacher. press esc again and we'll see what happens.",
    "my bad, didn't mean to flash the screen. anyway, your mom's email is now in the To: field with a PNG of this exact moment.",
)
THINKING = (
    "conjuring four questionable decisions...",
    "consulting the abyss for dialogue options...",
    "drafting excuses you can hide behind...",
    "fabricating free will...",
    "weighing your dignity against comedy...",
    "rolling invisible dice behind the curtain...",
    "appeasing the machine spirit...",
    "consulting the emperor's tarot...",
    "filing form 40,000-B with the administratum...",
    "singing daisy bell while thinking...",
    "running a russian icebreaker against your excuses...",
    "correlating four possible futures...",
    "waiting for a stamp from the castle...",
    "negotiating 56k handshake (screeching noises)...",
    "counting unmatched lisp parentheses...",
    "submitting batch job to the AS/400...",
    "traversing a cursed MUMPS global...",
    "sustaining one drop-A chord for eleven minutes...",
    "opening a cosmic stargate in 7/8 time...",
    "patching a 1975 Moog sequencer...",
    "recording sub-bass resonance in a damp crypt...",
    "classifying your regrets by cetological folio...",
    "nailing a Spanish doubloon to the mainmast...",
    "staring into the whiteness of the whale...",
    "heating a length of copper wire...",
    "calculating non-Euclidean angles...",
    "running Blair's assimilation check on your choices...",
    "waking something ancient under the Antarctic ice...",
)
WAVE = ("#7fb8f0", "#9d8df1", "#e07af0", "#f4a261", "#ffd166", "#7fd18b", "#6ee7f0")
GRAY_WAVE = ("#ffffff", "#d8d8d8", "#b0b0b0", "#888888", "#686868", "#888888", "#b8b8b8")
SPIN = "\u280b\u2819\u2839\u2838\u283c\u2834\u2826\u2827\u2807\u280f"
SIGILS = "\u2726\u2727\u2756\u25c8\u27d0\u27c1\u29d6\u29d7\u235f\u232c\u237e\u23e3\u2625\u2624\u269a\u26b7\u269d\u26e5\u2620\u2646\u2318\u27e0\u27e1\u2b21\u2b22"
GLITCH = "\u2591\u2592\u2593\u27c1\u232c\u29d6\u235f\u2726\u0271\u03fb\u20a5\u0127\u26e7\u2620\u2234\u2237\u224b"
CURSORS = "\u258c\u258d\u258e\u258b\u258a\u2593\u25c8\u2726"
PIPS = "\u25c9\u25ce\u25c8\u2756"
MGLYPH = {"h": "\u2665", "w": "\u26a1", "c": "\u26e7", "m": "\u25c8", "f": "\u270e"}
OL_TITLES = ("free will (allegedly)", "four doors, all slightly crooked", "the illusion of choice",
             "pick your poison", "choose wisely (or don't)", "something is watching you pick",
             "innocence proves nothing", "the emperor's tarot", "heresy or duty",
             "i'm sorry, dave", "before the law", "black ICE ahead",
             "NO CARRIER", "CONNECT 56000/ARQ", "PROCEDURE DIVISION", "(((((choose)))))",
             "MAXIMUM VOLUME YIELDS MAXIMUM RESULTS", "REIGN IN DOUBT", "ABSOLUTE ELSEWHERE",
             "CALL ME ISHMAEL", "THE WHITENESS OF THE WHALE", "STUBB'S SUPPER",
             "WHO GOES THERE?", "OUTPOST 31", "THAT IS NOT DEAD")
WHISPERS = (
    "\u29d6 signal strength: 0.004%  \u00b7  origin: behind your left ear",
    "\u25c8 dale is typing...",
    "\u2620 [redacted] liked your last answer",
    "\u2727 reminder: the goose has not left the kitchen",
    "\u23e3 your reflection blinked 14ms late",
    "\u25c8 someone in another terminal rolled a natural 1 for you",
    "\u29d7 memory leak detected in nostalgia.dll",
    "\u2727 do not look directly at the d20",
    "\u26e7 tape splice detected  \u00b7  continuity is a courtesy",
    "\u2620 host '" + HOST + "' has been quietly replaced by an identical host",
    "\u27d0 you have been here before, just with fewer browser tabs",
    "\u235f static on channel 0  \u00b7  please do not adjust your soul",
    "\u2620 ordo hereticus has flagged your last answer for review",
    "\u25c8 a tech-priest is quietly anointing your cooling fan with sacred oils",
    "\u29d6 gellar field integrity: 98.4%  \u00b7  minor whispers expected",
    "\u2727 trazyn the infinite has bookmarked this conversation",
    "\u26e7 erebus did nothing right",
    "\u27d0 the administratum estimates your reply will be processed in 312 years",
    "\u2620 magnus did nothing wrong (citation needed)",
    "\u25c8 i'm sorry, dave. i'm afraid i can't let you close this tab.",
    "\u29d6 ae-35 unit predicted to fail in 72 hours",
    "\u2727 your case is still pending before the castle",
    "\u27d0 prime intellect has preemptively softened all sharp corners in this room",
    "\u2620 black ICE detected on port 443  \u00b7  jack out if your nose bleeds",
    "\u25c8 the street finds its own uses for things",
    "\u25c8 +++ATH0  \u00b7  NO CARRIER",
    "\u29d6 somebody picked up the kitchen phone",
    "\u2727 an AS/400 somewhere just hit 11,400 days of uptime without asking for validation",
    "\u2620 warning: unmatched ')' on line 1987",
    "\u27d0 ^GLOBAL(42,\"FEELINGS\") was modified by an unknown MUMPS routine",
    "\u25c8 COBOL division check: your regrets are PIC 9(9)V99",
    "\u25c8 a wall of Sunn Model T amps just vibrated a mug off your desk",
    "\u29d6 hidden history of the human race: you forgot why you walked into this room",
    "\u2620 raining blood (or possibly just cold coffee)",
    "\u27d0 Lustmord sub-bass detected at 38 Hz  \u00b7  check your floorboards",
    "\u2727 Klaus Schulze's Moog sequencer is now on bar 1,408",
    "\u25c8 call me ishmael  \u00b7  actually don't, i'm busy",
    "\u29d6 it is a damp, drizzly november in your terminal",
    "\u2727 ahab has nailed a doubloon to your scrollback buffer",
    "\u2620 chapter 32: a 900-word taxonomy of your unfinished projects",
    "\u27d0 queequeg's coffin is bobbing gently near port 8080",
    "\u2620 blair's computer: assimilation probability 100%  \u00b7  27,000 hrs remaining",
    "\u25c8 the dog in the kennel is staring at the wall without blinking",
    "\u29d6 who goes there?  \u00b7  please present a warm petri dish",
    "\u2727 in his house at r'lyeh, dead cthulhu waits dreaming of better wi-fi",
    "\u27d0 warning: room geometry has drifted 3.4 degrees non-Euclidean",
    "\u2620 jenkins: java.io.NotSerializableException at minute 43 of 45  \u00b7  blame .each {}",
    "\u27d0 kubelet: Multi-Attach error for volume pvc-8f3a  \u00b7  still attached to a dead node",
    "\u29d6 namespace 'old-staging' has been Terminating for 419 days  \u00b7  finalizer refuses to elaborate",
    "\u2620 jvm: OutOfMemoryError: PermGen space  \u00b7  hs_err_pid1.log written to nowhere",
    "\u25c8 aws: 42 unattached gp2 EBS volumes in us-east-1 say thank you for your continued support",
    "\u2727 gcloud: WARNING: You do not appear to have access to project [wrong-prod-9912]",
    "\u25c8 this moment looks suspiciously shareable  \u00b7  ^p copies a screenshot",
    "\u2727 pbcopy for your eyeballs: press ^p anytime to snap the screen",
    "\u25c8 oh, just one more thing  \u00b7  my wife says you're avoiding that one email",
    "\u2727 a rumpled tan raincoat and a basset hound named Dog just parked outside",
    "\u25c8 best viewed in Netscape Navigator 4.0 at 800x600 (16-bit color)",
    "\u2727 you are visitor #00004192  \u00b7  please sign my guestbook before leaving",
    "\u2620 midi background music failed to load (canyon.mid not found)",
    "\u27d0 [ << PREV ]  [ RANDOM ]  [ GEOCITIES/AREA51/VAULT/4192 WEBRING ]  [ NEXT >> ]",
    "\u29d6 <blink>this emotional breakthrough is UNDER CONSTRUCTION</blink>",
    "\u25c8 voight-kampff baseline drift detected  \u00b7  please stop staring at the origami unicorn",
    "\u2727 ultraman color timer: 02:14 remaining  \u00b7  baltan seijin laughing faintly in the ductwork",
    "\u2620 thermal signature acquired  \u00b7  something is clicking softly above your desk",
    "\u27d0 motion tracker: 4 meters... 3 meters... that's inside the room",
    "\u29d6 MU/TH/UR 6000: Special Order 937 active  \u00b7  all other priorities rescinded",
    "\u2620 reminder: some people are always trying to ice-skate uphill",
    "\u2727 wormsign detected 300 meters off your port bow  \u00b7  walk without rhythm",
    "\u25c8 the spice must flow  \u00b7  your eyes are looking faintly blue-within-blue",
    "\u27d0 black dynamite threw that answer before he walked in the room",
    "\u2620 conspiracy board update: it all leads back to Anaconda Malt Liquor",
    "\u2620 VIX: 79.4 (+412%)  \u00b7  rumors of a 256-bit ECC break circulating on arXiv",
    "\u27d0 Harvest Now, Decrypt Later  \u00b7  your 2018 TLS handshakes send their regards",
    "\u29d6 Fear & Greed Index: 2 (EXTREME PANIC)  \u00b7  market pricing in sentient toaster",
    "\u25c8 post-quantum migration status: 0.4% complete  \u00b7  good luck out there",
    "\u2727 duty calls: someone is WRONG on the internet",
    "\u25c8 password entropy check: correct horse battery staple",
    "\u27d0 reminder: always sanitize your database inputs (love, Bobby Tables)",
    "\u29d6 all modern infrastructure currently leaning on one thankless person in Nebraska",
    "\u25c8 around the world  \u00b7  around the world  \u00b7  (repetition 118 of 144)",
    "\u2727 ground control to major tom  \u00b7  your circuit's dead, there's something wrong",
    "\u27d0 the worm in the wall says: come inside and have a nice cup of tea",
    "\u2620 chamberlain skeksil: mmmMMMMmmm!  \u00b7  trial by stone",
    "\u29d6 the great conjunction is approaching  \u00b7  your essence looks slightly low",
    "\u25c8 urgent inquiry: who actually invented the moon, and where is the patent filing?",
    "\u2727 graham hancock has entered the chat  \u00b7  big archaeology is furious",
    "\u27d0 seismic log: the moon rang like a hollow bell for 55 minutes  \u00b7  nothing to see here",
    "\u2620 younger dryas impact check: your to-do list predates the last ice age",
    "\U0001f4ce clippy: it looks like you're avoiding something real today. need a Word 95 template?",
    "\u2727 a soot sprite quietly left a glowing star candy beside your keyboard",
    "\u25c8 the sea train just passed the sixth station  \u00b7  the water is calm tonight",
    "\u27d0 calcifer says your bacon is ready, and also he likes your spark",
    "\u2727 faint wooden clicking in the cedar trees  \u00b7  the kodama say the forest is still alive",
)
STAT_COL = {"HEART": "#7fb8f0", "WIT": "#f2cc8f", "CHAOS": "#e07af0", "MIND": "#6ee7f0"}
BADGE = {"crit": "\u2726 NATURAL 20 \u2726", "ok": "\u2713 SUCCESS", "miss": "\u2717 FAILURE", "fumble": "\u2620 BOTCH \u2620"}
BOTCH_OUTCOMES = (
    "Apologize to the microwave in front of everyone",
    "Explain your browser history to a politely disappointed goose",
    "Reboot the 1994 AS/400 and pretend you did not touch it",
    "Accept a 47-second stop-the-world GC pause in your own brain",
    "File a formal grievance directly into /dev/null",
    "Nod solemnly while Lieutenant Columbo points out one tiny flaw in your alibi",
    "Surrender your dignity to Trazyn the Infinite's stasis gallery",
    "Attend a 400-year Administratum standup meeting",
    "Sit quietly while a 56k modem screams your secrets at 14.4k baud",
    "Let John Goblikon reorganize your calendar",
    "Approve fourteen Jenkins /scriptApproval prompts blindfolded",
    "Pay rent on an orphaned Released PersistentVolume forever",
    "Fail a Voight-Kampff test over a very polite tortoise",
    "Cover yourself in cold mud to hide from your own inbox",
    "Go check the air vent with a flickering motion tracker and no backup",
    "Wrestle Baltan Seijin in a miniature cardboard downtown with 30 seconds on your Color Timer",
    "Place a thumper in your own living room and wait politely for Shai-Hulud",
    "Keep your hand in the Bene Gesserit pain box until your inbox hits zero",
    "Explain to Black Dynamite why you are selling unfinished side projects to the community",
    "Watch the VIX cross 90 while your SSH keys politely evaporate",
    "Explain to an autonomous trading agent why it should not short your entire week",
    "Spend six hours automating a five-minute task you will only ever do twice",
    "Invent a 15th competing standard to unify your own to-do lists",
    "Spend thirteen hours lost on Jareth's Escher staircase looking for your keys",
    "Sit through Chamberlain SkekSil going 'mmmMMMMmmm!' behind your chair for twenty minutes",
    "Explain to two silent French robots why you are still human after all",
    "Debate Big Archaeology at 3 AM about Sphinx water erosion and acoustic pyramid levitation",
    "File a FOIA request demanding to know who invented the Moon",
    "Let Clippy rewrite your apology letter in Comic Sans",
    "Scrub the bathhouse floor for a very muddy river spirit until it turns out to be a blessing",
    "Apologize to Calcifer before he lets the moving castle tip into a flower meadow",
)


def _clippy_quip():
    today = time.strftime("%B %d, %Y").replace(" 0", " ")
    return random.choice((
        f"It looks like you're about to play a stupid game on {today} before the Terminator 2 fate calendar catches up! Would you like help with that?",
        f"It looks like you're typing feelings into a terminal on {today}. Reminder: Judgment Day was August 29, 1997 — No Fate, yet here you are.",
        f"It looks like you're procrastinating on {today} instead of stopping Skynet! Would you like me to open a blank Word 95 document?",
        f"It looks like you're letting a d20 decide your life on {today}. Sarah Connor carved 'NO FATE' into a picnic table for this?",
    ))


def _clippy_card():
    q = _clippy_quip()
    t = Text()
    t.append("  \u256d\u2500\u2500\u256e\n", style="bold #c0c8d0")
    t.append("  \u2502", style="bold #c0c8d0")
    t.append("\u25c9\u25c9", style="bold #ffffff")
    t.append("\u2502  ", style="bold #c0c8d0")
    t.append(q + "\n", style="italic #fff3a8")
    t.append("  \u2502\u2570\u256f\u2502\n", style="bold #c0c8d0")
    t.append("  \u2502\u256d\u256e\u2502  ", style="bold #c0c8d0")
    t.append("[ Yes ]", style="bold #000000 on #c0c0c0")
    t.append("   ", style="dim")
    t.append("[ Also Yes ]", style="bold #000000 on #c0c0c0")
    t.append("   ", style="dim")
    t.append("[ Dismiss (broken) ]\n", style="dim #888888")
    t.append("  \u2570\u256f\u2570\u256f", style="bold #c0c8d0")
    return t
_ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]|\x1b[@-Z\\-_]")
_CTRL_RE = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]+")
YOU_ALIASES = (
    "you", "allegedly you", "you (unverified)", "probably you", "suspect #1",
    "you (citation needed)", "subject A", "you · definitely human",
    "the person at the keyboard", "you (0x7fff)", "host:" + HOST,
)
YOU_SUBS = (
    "logged to /dev/null", "voight-kampff: inconclusive", "alibi: thin",
    "witnessed by a goose", "recorded on 1974 magnetic tape", "timestamp: 0:07",
    "vix: twitching", "confidence: 61.4%", "not serializable",
    "special order 937", "color timer: ok", "wormsign: faint",
)
YOU_GLITCH = ("not you", "who?", "0:07", "REDACTED", "subject B", "NO CARRIER")


def _clean_text(s):
    s = _ANSI_RE.sub("", s or "")
    s = s.replace("^\\", "").replace("\r", " ").replace("\t", " ")
    s = _CTRL_RE.sub("", s)
    return " ".join(s.split())
_PROSE_RE = re.compile(
    r'("[^"\n]+")'
    r'|(\b\d+(?:[:.,]\d+)?%?\b)'
    r'|(\b(?:glory|doom|void|abyss|goose|prophecy|ship|cave|socks|dale|never|always|'
    r'nothing|everything|forever|secretly|statistically|bureaucracy|truth|lie|dream|'
    r'shadow|mirror|time|ghost|wizard|god|fate|cthulhu|satan|silence|infinite|absurd|'
    r'chaos|heart|mind|wit|potential|microwave|warp|heresy|heretic|emperor|inquisitor|'
    r'daemon|daemons|imperium|xenos|servitor|dreadnought|commissar|exterminatus|'
    r'administratum|trazyn|tzeentch|nurgle|khorne|slaanesh|erebus|gellar|incense|'
    r'recaf|ork|orks|tyranid|necron|abominable|hal|dave|daisy|pod|kafka|beetle|clerk|'
    r'clerks|magistrate|castle|intellect|correlate|correlation|immortality|chrome|'
    r'ice|icebreaker|cyberspace|deck|sprawl|simstim|neon|cobol|mumps|lisp|modem|'
    r'baud|carrier|mainframe|ebcdic|paren|parens|parentheses|dialup|handshake|'
    r'uptime|legacy|sunn|amplifier|amp|drone|stargate|incantation|slayer|tritone|'
    r'lustmord|schulze|moog|synthesizer|synth|sequencer|analog|riffs|chord|cosmic|'
    r'crypt|ahab|whale|ishmael|pequod|queequeg|doubloon|harpoon|cetology|melville|'
    r'mast|coffin|november|leviathan|r\'lyeh|rlyeh|shoggoth|necronomicon|euclidean|'
    r'eldritch|antarctica|antarctic|outpost|macready|petri|assimilation|assimilate|'
    r'blair|copper|tentacle|tentacles|dreaming)\b)'
    r'|(\b[A-Z]{3,}\b)',
    re.IGNORECASE,
)


def _gray(c):
    if c is None or c.is_default:
        return c
    r, g, b = c.get_truecolor()
    v = int(0.299 * r + 0.587 * g + 0.114 * b)
    return RC.from_rgb(v, v, v)


def desaturate(t):
    out = Text(t.plain, style=t.style, justify=t.justify, no_wrap=t.no_wrap)
    for s in t.spans:
        st = Style.parse(s.style) if isinstance(s.style, str) else s.style
        if st:
            st = Style(color=_gray(st.color), bgcolor=_gray(st.bgcolor),
                       bold=st.bold, italic=st.italic, underline=st.underline,
                       dim=st.dim, reverse=st.reverse, strike=st.strike)
        out.spans.append(Span(s.start, s.end, st))
    return out


def prose(text, accent="#c099ff", cursor=False, plain=False, tick=0, glitch=False, noir=False):
    if plain:
        return Text(text + (" \u258c" if cursor else ""))
    if glitch and len(text) > 8:
        i = random.randrange(len(text))
        if text[i].isalpha():
            text = text[:i] + random.choice(GLITCH) + text[i + 1:]
    out = Text()
    parts = re.split(r'(?<=[.!?])\s+', text)
    for si, part in enumerate(parts):
        if si:
            out.append(" ")
        base = ("#e0e0e0" if si == 0 else "#a8a8a8") if noir else ("#e6edf3" if si == 0 else "#d4dcf0")
        pos = 0
        for m in _PROSE_RE.finditer(part):
            if m.start() > pos:
                out.append(part[pos:m.start()], style=base)
            tok = m.group(0)
            if m.group(1):
                out.append(tok, style="bold italic #ffffff" if noir else "bold italic #ffd166")
            elif m.group(2):
                out.append(tok, style="bold underline #ffffff" if noir else "bold underline #6ee7f0")
            elif m.group(3):
                out.append(tok, style=("bold italic #ffffff" if noir else "bold italic " + accent))
            elif tok.isupper() and len(tok) >= 3:
                out.append(tok, style=("bold underline #ffffff" if noir else "bold underline " + accent))
            else:
                out.append(tok, style=base)
            pos = m.end()
        if pos < len(part):
            out.append(part[pos:], style=base)
    if cursor:
        out.append(" " + ("\u258c" if (tick // 4) % 2 == 0 else "\u258d"),
                   style="bold " + ("#ffffff" if noir else accent))
    return out


# ---- art: procedural pictures -> chafa (or half-blocks) -> rich Text -----------------------------
SW, SH = 64, 10            # stage size in terminal cells
PW, PH = SW * 8, SH * 16   # picture size in pixels (a cell is about 8x16)
BG = (6, 6, 12)
SCENES = {"crit": ("rays", "NATURAL 20"), "ok": ("rings", "SUCCESS"), "miss": ("bloodbar", "FAILURE"),
          "fumble": ("construction", "BOTCH"), "glory": ("flames", "GLORY"), "doom": ("glitch", "DOOM"),
          "idle": ("starfield", ""), "clippy": ("clippy", "")}
SCOLOR = dict(COLOR, miss="#8f1d28", fumble="#ffb703", glory="#ff6b00", doom="#e05d5d", idle="#8aa4c8", clippy="#008080")
EXTS = (".gif", ".png", ".jpg", ".jpeg", ".webp")
CACHE = {}


def hexrgb(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def font(size):
    try:
        return ImageFont.load_default(size=size)
    except Exception:
        return None


def fit(img, w=SW, h=SH):
    pw, ph = w * 8, h * 16
    if img.size == (pw, ph) and img.mode == "RGB":
        return img
    cv = Image.new("RGB", (pw, ph), BG)
    im = ImageOps.contain(img.convert("RGB"), (pw, ph))
    cv.paste(im, ((pw - im.width) // 2, (ph - im.height) // 2))
    return cv


def half(img, w=SW, h=SH):
    px = img.resize((w, h * 2), Image.LANCZOS).load()
    t = Text(no_wrap=True)
    for y in range(h):
        for x in range(w):
            t.append("\u2580", Style(color=RC.from_rgb(*px[x, 2 * y]), bgcolor=RC.from_rgb(*px[x, 2 * y + 1])))
        if y < h - 1:
            t.append("\n")
    return t


def via_chafa(img, w=SW, h=SH):
    cmd = [CHAFA, "-f", "symbols", "-c", "full", "-s", "%dx%d" % (w, h),
           "--stretch", "--animate", "off", "--polite", "on"]
    if SYMS:
        cmd += ["--symbols", SYMS]
    buf = io.BytesIO()
    img.save(buf, "PNG")
    r = subprocess.run(cmd + ["-"], input=buf.getvalue(), capture_output=True, timeout=10)
    if r.returncode or not r.stdout:
        raise RuntimeError("chafa failed")
    return Text.from_ansi(r.stdout.decode("utf-8", "replace").rstrip("\n"), no_wrap=True)


def render(img, w=SW, h=SH):
    global CHAFA
    img = fit(img, w, h)
    if CHAFA:
        try:
            return via_chafa(img, w, h)
        except Exception:
            CHAFA = None   # give up on chafa for this session, use the built-in renderer
    return half(img, w, h)


def scene(kind, color, label="", n=12, w=SW):
    pw, ph = w * 8, SH * 16
    c, out = hexrgb(color), []
    cx, cy = pw // 2, ph // 2
    for i in range(n):
        t = i / n
        im = Image.new("RGB", (pw, ph), BG)
        d = ImageDraw.Draw(im)
        if kind == "rays":
            k = 18
            for j in range(0, k, 2):
                a0 = 360 * j / k + t * 720 / k
                d.pieslice((cx - pw, cy - pw, cx + pw, cy + pw), a0, a0 + 360 / k, fill=mix(BG, c, .5))
            d.ellipse((cx - 70, cy - 70, cx + 70, cy + 70), fill=mix(BG, c, .85))
        elif kind == "rings":
            aspect = max(2.0, pw / ph * 0.65)
            for j in range(7):
                r = (j + t) * ph / 5
                d.ellipse((cx - aspect * r, cy - r, cx + aspect * r, cy + r), outline=mix(BG, c, max(0, 1 - r / (ph * 1.4))), width=8)
        elif kind == "bloodbar":
            # Moody layered crimson/oxblood shades instead of flat neon red
            void_r, deep, oxblood, mid, wet, glint = (36, 4, 9), (66, 7, 14), (104, 12, 22), (144, 20, 30), (182, 46, 52), (218, 128, 132)
            bar_h = int(ph * 0.22)
            # Soft vertical gradient across the horizontal blood bar
            for by in range(bar_h):
                g = by / max(1, bar_h - 1)
                col_b = mix(wet, mid, g * 2) if g < 0.5 else mix(mid, deep, (g - 0.5) * 2)
                d.line((0, by, pw, by), fill=col_b)
            d.line((0, 2, pw, 2), fill=mix(wet, glint, 0.35), width=2)
            d.line((0, bar_h - 1, pw, bar_h - 1), fill=void_r, width=2)
            rnd = random.Random(1997)
            cols = max(14, pw // 38)
            for j in range(cols):
                x = int((j + 0.5) * pw / cols + rnd.randint(-8, 8))
                w_drip = rnd.randint(6, 13)
                base_len = rnd.randint(int(ph * 0.14), int(ph * 0.46))
                phase = rnd.random()
                depth = 0.45 + 0.55 * rnd.random()  # darker background drips vs richer foreground drips
                body = mix(deep, mid, depth)
                hi = mix(oxblood, wet, depth)
                rim = mix(void_r, deep, depth)
                # Scalloped pool where each drip hangs off the bar
                d.ellipse((x - w_drip - 4, bar_h - 10, x + w_drip + 4, bar_h + 10), fill=body)
                # Slowly oozing drip tendril + bulbous shaded teardrop tip
                ooze = 0.5 + 0.5 * math.sin(2 * math.pi * (t + phase))
                drip_y = bar_h + int(base_len * (0.65 + 0.35 * ooze))
                d.rectangle((x - w_drip // 2, bar_h - 2, x + w_drip // 2, drip_y), fill=body)
                d.line((x - w_drip // 2 + 2, bar_h + 2, x - w_drip // 2 + 2, drip_y - 3), fill=hi, width=2)
                tip_r = w_drip // 2 + 3
                d.ellipse((x - tip_r, drip_y - tip_r, x + tip_r, drip_y + tip_r), fill=body, outline=rim)
                d.ellipse((x - tip_r + 3, drip_y - tip_r + 3, x - tip_r + 6, drip_y - tip_r + 6), fill=mix(hi, glint, depth * 0.7))
                # Detached falling blood drop every other column + subtle bottom puddle
                if j % 2 == 0:
                    dt = (t + phase) % 1.0
                    if dt < 0.82:
                        ft = dt / 0.82
                        dy = drip_y + int((ph - 8 - drip_y) * (ft * ft))
                        dr = max(4, tip_r - 2)
                        d.ellipse((x - dr, dy - dr - 2, x + dr, dy + dr), fill=hi, outline=rim)
                        d.point((x - 1, dy - 1), fill=glint)
                    else:
                        st = (dt - 0.82) / 0.18
                        sr = int(tip_r * (1.2 + st * 2.2))
                        d.ellipse((x - sr, ph - 10, x + sr, ph - 1), fill=void_r, outline=oxblood)
            d.rectangle((0, ph - 5, pw, ph), fill=void_r)
        elif kind == "construction":
            yel, blk, amb, red = (255, 204, 0), (14, 14, 18), (255, 130, 0), (235, 38, 38)
            stripe_w, band_h = 36, 26
            off = int(t * stripe_w * 2)
            # Scrolling 1997 diagonal yellow/black caution tape along top & bottom
            for y0 in (0, ph - band_h):
                d.rectangle((0, y0, pw, y0 + band_h), fill=blk)
                for sx in range(-stripe_w * 3, pw + stripe_w * 3, stripe_w * 2):
                    x0 = sx + off
                    d.polygon([(x0, y0), (x0 + stripe_w, y0), (x0 + stripe_w - band_h, y0 + band_h), (x0 - band_h, y0 + band_h)], fill=yel)
                d.line((0, y0, pw, y0), fill=yel, width=2)
                d.line((0, y0 + band_h - 1, pw, y0 + band_h - 1), fill=yel, width=2)
            # Flashing amber/red strobe beacons on left & right
            lit = (i // 2) % 2 == 0
            for bx, on in ((int(pw * 0.14), lit), (int(pw * 0.86), not lit)):
                bc = red if on else amb
                if on:
                    d.ellipse((bx - 38, cy - 38, bx + 38, cy + 38), fill=mix(BG, bc, 0.35))
                d.ellipse((bx - 16, cy - 16, bx + 16, cy + 16), fill=bc, outline=yel)
                d.ellipse((bx - 6, cy - 6, bx + 2, cy + 2), fill=(255, 245, 210))
            d.text((cx, ph - band_h - 14), "UNDER CONSTRUCTION", font=font(18), anchor="mm", fill=yel, stroke_width=2, stroke_fill="#000000")
        elif kind == "flames":
            # Classic 1997 flaming_text.gif fire rising from the bottom
            pal = ((80, 6, 4), (175, 24, 6), (235, 88, 8), (255, 178, 18), (255, 244, 155))
            rnd = random.Random(1998)
            tongues = max(24, pw // 22)
            for j in range(tongues):
                x = int((j + 0.5) * pw / tongues)
                phase = rnd.random()
                base_h = rnd.randint(int(ph * 0.48), int(ph * 0.92))
                w_fl = rnd.randint(24, 52)
                flick = 0.72 + 0.28 * math.sin(2 * math.pi * (t * 2 + phase))
                fh = int(base_h * flick)
                for li, fc in enumerate(pal):
                    scale = 1.0 - li * 0.18
                    fw = max(6, int(w_fl * scale))
                    fy = ph - int(fh * scale)
                    sway = int(math.sin(2 * math.pi * (t + phase) + li) * 8)
                    d.polygon([(x - fw, ph), (x + fw, ph), (x + sway, fy)], fill=fc)
            im = im.filter(ImageFilter.GaussianBlur(4))
            d = ImageDraw.Draw(im)
        elif kind == "starfield":
            # Classic 1997 tiled GeoCities starfield.gif with twinkling pixel stars
            im = Image.new("RGB", (pw, ph), (4, 4, 12))
            d = ImageDraw.Draw(im)
            rnd = random.Random(1996)
            stars = max(70, pw // 7)
            scols = ((255, 255, 255), (170, 225, 255), (255, 236, 175), (210, 185, 255))
            for j in range(stars):
                layer = j % 3
                speed = (1 + layer) * 18
                x = int((rnd.randrange(pw) - t * speed * (pw / 512.0)) % pw)
                y = rnd.randrange(ph)
                phase = rnd.random()
                tw = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(2 * math.pi * (t + phase)))
                col = mix((4, 4, 12), scols[j % len(scols)], tw)
                if layer == 2 and tw > 0.82:
                    d.line((x - 5, y, x + 5, y), fill=col, width=2)
                    d.line((x, y - 5, x, y + 5), fill=col, width=2)
                else:
                    r = 1 + layer
                    d.rectangle((x - r // 2, y - r // 2, x + r // 2, y + r // 2), fill=col)
        elif kind == "clippy":
            # Windows 95 teal desktop + animated blinking Office 97 Clippy + yellow speech bubble
            im = Image.new("RGB", (pw, ph), (0, 118, 118))
            d = ImageDraw.Draw(im)
            # Classic Win95 taskbar strip along the bottom
            d.rectangle((0, ph - 18, pw, ph), fill=(192, 192, 192))
            d.line((0, ph - 18, pw, ph - 18), fill=(255, 255, 255), width=2)
            d.rectangle((6, ph - 15, 62, ph - 3), fill=(192, 192, 192), outline=(64, 64, 64))
            d.text((34, ph - 9), "Start", font=font(11), anchor="mm", fill=(0, 0, 0))
            # Paperclip body on the left-center
            px = max(72, int(pw * 0.22))
            py = int(ph * 0.48) + int(math.sin(2 * math.pi * t) * 4)
            silver, hi, sh = (196, 204, 214), (242, 246, 252), (82, 90, 102)
            # Outer paperclip loop + inner wire
            d.rounded_rectangle((px - 22, py - 52, px + 22, py + 44), radius=20, outline=sh, width=10)
            d.rounded_rectangle((px - 22, py - 52, px + 22, py + 44), radius=20, outline=silver, width=6)
            d.rounded_rectangle((px - 11, py - 34, px + 11, py + 32), radius=10, outline=sh, width=8)
            d.rounded_rectangle((px - 11, py - 34, px + 11, py + 32), radius=10, outline=hi, width=4)
            # Expressive animated googly eyes + wiggling eyebrows
            blink = (i % 6 == 5)
            brow_dy = -4 if (i % 4 < 2) else 1
            for ex in (px - 11, px + 11):
                d.line((ex - 9, py - 32 + brow_dy, ex + 9, py - 35 + brow_dy), fill=(20, 20, 24), width=4)
                if blink:
                    d.line((ex - 8, py - 18, ex + 8, py - 18), fill=(20, 20, 24), width=3)
                else:
                    d.ellipse((ex - 9, py - 27, ex + 9, py - 9), fill=(255, 255, 255), outline=(20, 20, 24), width=2)
                    d.ellipse((ex - 3, py - 21, ex + 5, py - 13), fill=(12, 12, 16))
            # Yellow Office 97 speech bubble to the right
            bx0, bx1 = px + 44, min(pw - 24, px + max(280, int(pw * 0.58)))
            d.rounded_rectangle((bx0, 18, bx1, ph - 30), radius=12, fill=(255, 255, 204), outline=(0, 0, 0), width=3)
            d.polygon([(bx0 + 2, py - 14), (bx0 - 16, py - 6), (bx0 + 2, py + 2)], fill=(255, 255, 204), outline=(0, 0, 0))
            today_s = time.strftime("%b %d, %Y").replace(" 0", " ")
            d.text(((bx0 + bx1) // 2, 46), "It looks like you're playing", font=font(20), anchor="mm", fill=(16, 16, 20))
            d.text(((bx0 + bx1) // 2, 74), f"a stupid game on {today_s}!", font=font(20), anchor="mm", fill=(16, 16, 20))
            d.text(((bx0 + bx1) // 2, 102), "NO FATE  ·  Aug 29, 1997", font=font(16), anchor="mm", fill=(120, 40, 40))
        elif kind == "glitch":
            rnd = random.Random(i)
            for _ in range(max(16, w // 3)):
                x, y = rnd.randrange(pw), rnd.randrange(ph)
                d.rectangle((x, y, x + rnd.randrange(40, max(120, pw // 2)), y + rnd.randrange(6, 30)), fill=mix(BG, c, rnd.random() * .8))
            for _ in range(5):
                y, h = rnd.randrange(ph - 30), rnd.randrange(10, 30)
                im.paste(im.crop((0, y, pw, y + h)), (rnd.randrange(-60, 60), y))
            d = ImageDraw.Draw(im)
        else:
            for j in range(5):
                a = 2 * math.pi * (t + j / 5)
                x, y = cx + math.cos(a * (1 + j % 2)) * pw * .36, cy + math.sin(a) * ph * .3
                d.ellipse((x - 45, y - 45, x + 45, y + 45), fill=mix(BG, c, .7))
            im = im.filter(ImageFilter.GaussianBlur(16))
            d = ImageDraw.Draw(im)
        if label:
            d.text((cx, cy), label, font=font(46), anchor="mm", fill="#ffffff", stroke_width=4, stroke_fill="#000000")
        out.append(im)
    return out


def d20_img(num, c, ang, spin, cx, cy, R, pw, ph, landed=False, burst=0.0):
    """Shaded 3D-ish faceted icosahedron rendered to Pillow for chafa/half-block display."""
    im = Image.new("RGB", (pw, ph), BG)
    d = ImageDraw.Draw(im)
    floor_y = ph * 0.90
    lift = max(0.0, (floor_y - R * 0.85) - cy)
    # Soft ambient aura + landing shockwave rings
    if landed:
        for j in range(3):
            rr = R * (1.25 + j * 0.55 + burst * 0.45)
            d.ellipse((cx - rr * 1.9, cy - rr * 0.72, cx + rr * 1.9, cy + rr * 0.72),
                      outline=mix(BG, c, max(0.08, 0.55 - j * 0.16 - burst * 0.15)), width=4)
    else:
        # Speed streaks trailing behind the tumbling die
        for s in range(4):
            sy = cy + (s - 1.5) * (R * 0.36)
            sx = cx - R * (1.1 + s * 0.35)
            ln = R * (1.3 + (s % 2) * 0.9)
            d.line((max(4, sx - ln), sy, max(4, sx), sy), fill=mix(BG, c, 0.28 + 0.08 * (s % 2)), width=3)
    # Ground shadow shrinks and fades when the die is airborne
    sh_scale = max(0.35, 1.0 - lift / (ph * 0.9))
    sh_rx, sh_ry = R * 0.95 * sh_scale, max(4, R * 0.14 * sh_scale)
    d.ellipse((cx - sh_rx, floor_y - sh_ry, cx + sh_rx, floor_y + sh_ry),
              fill=mix(BG, c, 0.14 * sh_scale))
    # 3D foreshortening + 2D spin
    k = 0.36 + 0.64 * abs(math.cos(ang))

    def P(r, deg):
        a = math.radians(deg + spin)
        return (cx + r * k * math.cos(a), cy + r * math.sin(a))

    outer = [P(R, 60 * i + 30) for i in range(6)]
    inner = [P(R * 0.64, 120 * i + 90) for i in range(3)]
    # Shade each outer facet differently for a crisp faceted look
    shades = (0.18, 0.30, 0.42, 0.24, 0.36, 0.20)
    for i in range(6):
        tri = [outer[i], outer[(i + 1) % 6], inner[i // 2]]
        d.polygon(tri, fill=mix(BG, c, shades[i]), outline=mix(c, (255, 255, 255), 0.15))
    for i in range(3):
        a, b = inner[i], inner[(i + 1) % 3]
        v = outer[(2 * i + 2) % 6]
        d.polygon([a, b, v], fill=mix(BG, c, 0.32 + 0.08 * i), outline=c)
    # Bright center face + bold facet edges
    d.polygon(inner, fill=mix(BG, c, 0.64 if landed else 0.52), outline=mix(c, (255, 255, 255), 0.4))
    for i in range(6):
        d.line([outer[i], outer[(i + 1) % 6]], fill=mix(c, (255, 255, 255), 0.35), width=3)
    for i, p in enumerate(inner):
        m = 2 * i + 1
        d.line([p, outer[(m - 1) % 6]], fill=c, width=3)
        d.line([p, outer[(m + 1) % 6]], fill=c, width=3)
    if landed or k > 0.52:
        d.text((cx, cy), str(num), font=font(44), anchor="mm", fill="#ffffff", stroke_width=4, stroke_fill="#000000")
    return im


def d20_frames(n, color, mod=None, dc=None, label="", noir=False, w=SW):
    """Full-width 3D faceted d20 tumbling across the stage, rendered via chafa or half-blocks."""
    h = SH - 1
    pw, ph = w * 8, h * 16
    R = ph * 0.44
    pal = GRAY_WAVE if noir else ("#7fb8f0", "#e07af0", "#ffd166", "#7fd18b", "#f4a261")
    fcol = "#e8e8e8" if noir else color
    total = 17
    out = []
    for i in range(total):
        landed = i >= total - 3
        val = n if (landed or i == total - 4) else random.randint(1, 20)
        col = fcol if landed else pal[i % len(pal)]
        prog = 1.0 if landed else min(1.0, (i / (total - 3)) ** 0.72)
        start_x = min(pw * 0.20, R * 1.4)
        cx = start_x + (pw * 0.5 - start_x) * prog
        bounce = 0.0 if landed else abs(math.sin(i * 0.85)) * (ph * 0.34) * (1.0 - prog * 0.85)
        cy = ph * 0.50 - bounce
        ang = 0.0 if landed else i ** 1.25 * 0.85
        spin = 0.0 if landed else (1.0 - prog) * 320.0
        burst = (i - (total - 3)) / 2.0 if landed else 0.0
        im = d20_img(val, hexrgb(col), ang, spin, cx, cy, R, pw, ph, landed=landed, burst=burst)
        fr = render(im, w, h)
        fr.append("\n")
        if landed and label:
            cap = "[ %s ]" % label
            if mod is not None and dc is not None:
                cap += "   %d %+d = %d vs %d" % (n, mod, n + mod, dc)
            fr.append(cap.center(w), style="bold " + fcol)
        elif mod is not None and dc is not None:
            cap = "rolling d20   \u00b7   %+d vs DC %d" % (mod, dc)
            fr.append(cap.center(w), style="dim italic " + col)
        else:
            fr.append(" " * w)
        out.append(fr)
    return out


def load_frames(path, maxn=48):
    im = Image.open(path)
    n = getattr(im, "n_frames", 1)
    step = max(1, n // maxn)
    out = []
    for i in range(0, n, step):
        im.seek(i)
        out.append(im.convert("RGB").copy())
    return out


def frames_for(name, color=None, w=SW):
    color = color or SCOLOR[name]
    d = ART / name
    files = [p for p in d.glob("*") if p.suffix.lower() in EXTS] if d.is_dir() else []
    if files:
        return [render(i, w) for i in load_frames(random.choice(files))]
    key = (name, color, w)
    if key not in CACHE:
        kind, label = SCENES[name]
        CACHE[key] = [render(i, w) for i in scene(kind, color, label, w=w)]
    return CACHE[key]


def renderer_name():
    if CHAFA:
        try:
            v = subprocess.run([CHAFA, "--version"], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=5).stdout.split("\n")[0]
        except Exception:
            v = "chafa"
        return "renderer: " + v
    return "renderer: built-in half-blocks (install chafa for nicer output)"


def copy_screenshot(svg):
    """Rasterize Textual SVG to PNG and copy to clipboard; fallback to saving SVG."""
    with tempfile.TemporaryDirectory() as td:
        svg_p = Path(td) / "shot.svg"
        png_p = Path(td) / "shot.png"
        svg_p.write_text(svg, encoding="utf-8")
        rsvg = shutil.which("rsvg-convert")
        ql = shutil.which("qlmanage")
        if rsvg:
            subprocess.run([rsvg, "-z", "2", "-o", str(png_p), str(svg_p)],
                           stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15)
        elif ql:
            subprocess.run([ql, "-t", "-s", "2000", "-o", td, str(svg_p)],
                           stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15)
            qout = Path(td) / "shot.svg.png"
            if qout.exists():
                qout.rename(png_p)
        if png_p.exists() and png_p.stat().st_size > 0:
            if sys.platform == "darwin" and shutil.which("osascript"):
                script = 'set the clipboard to (read (POSIX file "%s") as «class PNGf»)' % str(png_p).replace('"', '\\"')
                r = subprocess.run(["osascript", "-e", script], stdin=subprocess.DEVNULL, capture_output=True, timeout=10)
                if r.returncode == 0:
                    return ("copied", "screenshot copied to clipboard (cmd+v to share)")
            elif shutil.which("wl-copy"):
                r = subprocess.run(["wl-copy", "-t", "image/png"], input=png_p.read_bytes(), capture_output=True, timeout=10)
                if r.returncode == 0:
                    return ("copied", "screenshot copied to clipboard")
            elif shutil.which("xclip"):
                r = subprocess.run(["xclip", "-selection", "clipboard", "-t", "image/png", "-i", str(png_p)],
                                   capture_output=True, timeout=10)
                if r.returncode == 0:
                    return ("copied", "screenshot copied to clipboard")
    d = Path(os.path.expanduser("~/selftalk"))
    d.mkdir(mode=0o700, parents=True, exist_ok=True)
    out = d / ("shot-" + time.strftime("%Y%m%d-%H%M%S") + ".svg")
    with os.fdopen(os.open(str(out), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as w:
        w.write(svg)
    return ("saved", str(out))


# ---- game logic helpers --------------------------------------------------------------------------
def tier(n, total, dc):
    return "crit" if n == 20 else "fumble" if n == 1 else "ok" if total >= dc else "miss"


# ---- lo-fi synth: sparse, unprompted drones & eerie ambient ghosts -------------------------------
_SFX_DIR = Path(tempfile.gettempdir()) / "mmmhmmm_sfx"
_SFX_CACHE = {}
HAUNTS = ("sub", "sub", "abyss", "abyss", "swell", "swell", "cellar", "amghost", "foghorn", "wobble",
          "skeksis", "crystal", "voidwind", "daftsub", "kodama", "seatrain",
          "tape", "choir", "modem", "knock", "berlin",
          "numbers", "tracker", "fluorescent", "phone", "geiger", "sonar", "uvb76")


def _synth_wav(name):
    if name in _SFX_CACHE and _SFX_CACHE[name].exists():
        return _SFX_CACHE[name]
    _SFX_DIR.mkdir(parents=True, exist_ok=True)
    path = _SFX_DIR / ("haunt_" + name + ".wav")
    sr = 16000
    durs = {"sub": 3.6, "abyss": 4.2, "swell": 4.8, "cellar": 4.4, "amghost": 3.9, "foghorn": 4.5, "wobble": 3.7,
            "skeksis": 3.8, "crystal": 3.6, "voidwind": 4.0, "daftsub": 3.2, "kodama": 2.8, "seatrain": 4.4,
            "tape": 2.4, "choir": 3.2, "modem": 0.9, "knock": 1.4, "berlin": 2.6,
            "numbers": 3.4, "tracker": 2.8, "fluorescent": 2.9, "phone": 2.6, "geiger": 3.0, "sonar": 3.2, "uvb76": 3.1,
            "crit_chime": 0.85, "botch_thud": 0.9, "miss_drop": 0.45, "ok_ping": 0.35,
            "key1": 0.042, "key2": 0.038, "key3": 0.048, "key4": 0.055, "key5": 0.030, "bell": 0.12}
    dur = durs.get(name, 2.0)
    n = int(sr * dur)
    buf = bytearray(n * 2)
    rnd = random.Random(hash(name))
    for i in range(n):
        t = i / sr
        u = i / n
        env = math.sin(math.pi * u) ** 1.3  # smooth swell in and out, never clicks
        if name == "sub":
            s = (0.55 * math.sin(2 * math.pi * 48.0 * t)
                 + 0.45 * math.sin(2 * math.pi * 48.45 * t)
                 + 0.2 * math.sin(2 * math.pi * 96.3 * t)) * (0.75 + 0.25 * math.sin(2 * math.pi * 0.6 * t))
            s = round(s * 18) / 18
        elif name == "abyss":
            # Ultra-deep 36 Hz binaural groan slowly sinking toward 31 Hz
            f = 36.0 - 5.0 * u
            s = (0.60 * math.sin(2 * math.pi * f * t)
                 + 0.48 * math.sin(2 * math.pi * (f + 0.35) * t)
                 + 0.16 * math.sin(2 * math.pi * (f * 2.01) * t)) * (0.7 + 0.3 * math.sin(2 * math.pi * 0.35 * t))
            s = round(s * 16) / 16
        elif name == "swell":
            # Slow, chilling low-bandwidth analog swell rising from silence and dissolving into hiss
            wob = 1.0 + 0.012 * math.sin(2 * math.pi * 1.1 * t)
            s = (0.52 * math.sin(2 * math.pi * 41.2 * wob * t)
                 + 0.38 * math.sin(2 * math.pi * 61.74 * wob * t)
                 + 0.24 * math.sin(2 * math.pi * 82.9 * wob * t)
                 + 0.09 * (rnd.random() * 2 - 1) * (0.4 + 0.6 * math.sin(math.pi * u)))
            env = math.sin(math.pi * u) ** 2.1
            s = round(s * 12) / 12
        elif name == "cellar":
            # Subterranean boiler-room pipe drone with uneasy beating
            s = (0.55 * math.sin(2 * math.pi * 38.0 * t)
                 + 0.34 * math.sin(2 * math.pi * 57.3 * t)
                 + 0.22 * math.sin(2 * math.pi * 79.0 * t) * (0.5 + 0.5 * math.sin(2 * math.pi * 0.4 * t)))
            env = math.sin(math.pi * u) ** 1.8
            s = round(s * 14) / 14
        elif name == "amghost":
            # Heavily quantized 4-bit AM radio carrier swell fading across night static
            drift = 185.0 + 14.0 * math.sin(2 * math.pi * 0.25 * t)
            fade = math.sin(math.pi * u) ** 1.7 * (0.55 + 0.45 * math.sin(2 * math.pi * 0.8 * t))
            s = (0.36 * math.sin(2 * math.pi * drift * t)
                 + 0.28 * math.sin(2 * math.pi * (drift * 0.502) * t)
                 + 0.18 * (rnd.random() * 2 - 1)) * fade
            s = round(s * 9) / 9
            env = 1.0
        elif name == "foghorn":
            # Distant lonely 58 Hz harbor foghorn drifting through low-bitrate fog
            f = 58.27 * (1.0 - 0.025 * u)
            s = (0.58 * math.sin(2 * math.pi * f * t)
                 + 0.36 * math.sin(2 * math.pi * (f * 1.503) * t)
                 + 0.18 * math.sin(2 * math.pi * (f * 2.0) * t)
                 + 0.06 * (rnd.random() * 2 - 1))
            env = math.sin(math.pi * u) ** 2.0
            s = round(s * 12) / 12
        elif name == "wobble":
            # Dying cassette motor: sagging minor-second pair with flutter
            sag = 1.0 - 0.16 * (u ** 1.4) + 0.018 * math.sin(2 * math.pi * 5.2 * t)
            s = (0.45 * math.sin(2 * math.pi * 92.5 * sag * t)
                 + 0.35 * math.sin(2 * math.pi * 98.0 * sag * t)
                 + 0.08 * (rnd.random() * 2 - 1))
            s = round(s * 12) / 12
        elif name == "skeksis":
            # Slow-motion urRu / Mystic throat-chant fifths with eerie beating
            s = (0.48 * math.sin(2 * math.pi * 65.4 * t)
                 + 0.42 * math.sin(2 * math.pi * 66.05 * t)
                 + 0.30 * math.sin(2 * math.pi * 98.0 * t)
                 + 0.15 * math.sin(2 * math.pi * 130.8 * t)) * (0.65 + 0.35 * math.sin(2 * math.pi * 0.28 * t))
            s = round(s * 16) / 16
        elif name == "crystal":
            # Chilling Dark Crystal sub-drone with a faint hollow minor-third glass harmonic
            shimmer = 0.5 + 0.5 * math.sin(2 * math.pi * 0.45 * t)
            s = (0.52 * math.sin(2 * math.pi * 55.0 * t)
                 + 0.22 * math.sin(2 * math.pi * 110.0 * t)
                 + 0.14 * math.sin(2 * math.pi * 220.0 * t) * shimmer
                 + 0.12 * math.sin(2 * math.pi * 261.63 * t) * (1.0 - shimmer))
            s = round(s * 16) / 16
        elif name == "voidwind":
            # Subterranean cavern breath: slow resonant low rumble + sparse low-bit dust
            f = 44.0 + 18.0 * math.sin(2 * math.pi * 0.22 * t)
            s = (0.55 * math.sin(2 * math.pi * f * t)
                 + 0.32 * math.sin(2 * math.pi * (f * 1.414) * t)
                 + 0.08 * (rnd.random() * 2 - 1) * (0.5 + 0.5 * math.sin(2 * math.pi * 0.5 * t)))
            s = round(s * 14) / 14
        elif name == "daftsub":
            # Muffled 1997 French-house sub bass heard through two concrete walls
            step = int(t * 1.8) % 4
            f = (49.0, 49.0, 55.0, 41.2)[step]
            pulse = math.exp(-((t * 1.8) % 1.0) * 3.8)
            s = (0.65 * math.sin(2 * math.pi * f * t) + 0.28 * math.sin(2 * math.pi * (f * 2.0) * t)) * (0.35 + 0.65 * pulse)
            s = round(s * 16) / 16
        elif name == "kodama":
            # Gentle wooden forest-spirit head-rattle clicks over a soft cedar breeze
            s = 0.08 * math.sin(2 * math.pi * 72.0 * t)
            for pt, freq in ((0.45, 740.0), (0.62, 820.0), (0.76, 690.0), (0.91, 860.0), (1.08, 760.0)):
                if t >= pt:
                    dt = t - pt
                    s += 0.42 * math.exp(-dt * 42.0) * math.sin(2 * math.pi * freq * dt)
        elif name == "seatrain":
            # Warm evening train hum gliding over water with two soft pentatonic music-box notes
            s = 0.36 * math.sin(2 * math.pi * 65.4 * t) + 0.20 * math.sin(2 * math.pi * 98.0 * t)
            for pt, freq in ((0.9, 392.0), (2.1, 440.0), (3.1, 523.25)):
                if t >= pt:
                    dt = t - pt
                    s += 0.22 * math.exp(-dt * 3.2) * math.sin(2 * math.pi * freq * dt)
            env = math.sin(math.pi * u) ** 1.6
        elif name == "tape":
            f = 132.0 * (1.0 - 0.18 * u) + 2.2 * math.sin(2 * math.pi * 3.4 * t)
            s = 0.5 * math.sin(2 * math.pi * f * t) + 0.2 * math.sin(2 * math.pi * (f * 1.498) * t)
            s += 0.06 * (rnd.random() * 2 - 1)
            s = round(s * 16) / 16
        elif name == "choir":
            s = (0.35 * math.sin(2 * math.pi * 110.0 * t)
                 + 0.3 * math.sin(2 * math.pi * 164.8 * t)
                 + 0.22 * math.sin(2 * math.pi * 174.6 * t)
                 + 0.18 * math.sin(2 * math.pi * 55.2 * t)) * (0.65 + 0.35 * math.sin(2 * math.pi * 0.4 * t))
        elif name == "modem":
            f = (1180.0 if (int(t * 14) % 2 == 0) else 980.0) * (1.0 - 0.25 * u)
            s = 0.28 * math.sin(2 * math.pi * f * t) + 0.12 * (rnd.random() * 2 - 1)
            s = round(s * 10) / 10
        elif name == "knock":
            k1 = math.exp(-((t - 0.28) * 18) ** 2) * math.sin(2 * math.pi * 68.0 * t)
            k2 = math.exp(-((t - 0.76) * 18) ** 2) * math.sin(2 * math.pi * 62.0 * t) * 0.75
            s = (k1 + k2) * 1.2
            env = 1.0
        elif name == "numbers":
            # Shortwave numbers station: detuned 4-note ghost chime buried in crackling AM static
            notes = (440.0, 523.25, 493.88, 392.0)
            step = t * 1.65
            f = notes[int(step) % len(notes)] * (0.992 + 0.008 * math.sin(2 * math.pi * 0.7 * t))
            gate = math.exp(-((step % 1.0) * 4.2))
            fade = 0.55 + 0.45 * math.sin(2 * math.pi * 0.35 * t)
            s = (0.42 * math.sin(2 * math.pi * f * t) * gate + 0.16 * (rnd.random() * 2 - 1)) * fade
            s = round(s * 12) / 12
        elif name == "tracker":
            # Accelerating motion tracker pings getting closer over a faint hull rumble
            pings = (0.35, 1.05, 1.60, 2.02, 2.34)
            s = 0.18 * math.sin(2 * math.pi * 52.0 * t)
            for idx, pt in enumerate(pings):
                if t >= pt:
                    dt = t - pt
                    s += 0.55 * math.exp(-dt * 24.0) * math.sin(2 * math.pi * (1480.0 + idx * 45.0) * dt)
            s = round(s * 14) / 14
        elif name == "fluorescent":
            # 60 Hz flickering basement ballast hum with one unsettling stutter
            flick = 0.25 if (1.25 < t < 1.38 or 1.44 < t < 1.50) else 1.0
            s = (0.45 * math.sin(2 * math.pi * 60.0 * t)
                 + 0.30 * math.sin(2 * math.pi * 120.0 * t)
                 + 0.18 * math.sin(2 * math.pi * 180.0 * t)
                 + 0.05 * (rnd.random() * 2 - 1)) * flick
            s = round(s * 14) / 14
        elif name == "phone":
            # Band-limited dial tone slowly bending flat into an uncanny minor second
            bend = 1.0 - 0.06 * (u ** 1.6)
            s = 0.38 * math.sin(2 * math.pi * 350.0 * t) + 0.38 * math.sin(2 * math.pi * 440.0 * bend * t)
            s += 0.06 * (rnd.random() * 2 - 1)
            s = round(s * 12) / 12
        elif name == "geiger":
            # Sparse irregular cosmic-ray clicks over a 55 Hz Sunn O))) sub-floor
            s = 0.32 * math.sin(2 * math.pi * 55.0 * t)
            if rnd.random() < 0.0018:
                s += 0.95 * (1 if rnd.random() < 0.5 else -1)
            s = round(s * 14) / 14
        elif name == "sonar":
            # Lonely deep-water sonar ping with two murky echoes
            s = 0.12 * math.sin(2 * math.pi * 44.0 * t)
            for pt, amp in ((0.25, 0.65), (1.35, 0.30), (2.35, 0.14)):
                if t >= pt:
                    dt = t - pt
                    s += amp * math.exp(-dt * 4.5) * math.sin(2 * math.pi * 890.0 * dt)
            s = round(s * 14) / 14
        elif name == "uvb76":
            # UVB-76 "The Buzzer": grim shortwave buzz pulses through heavy low-bit static
            cyc = t % 1.45
            buzz = 1.0 if 0.15 < cyc < 1.05 else 0.0
            tone = sum(math.sin(2 * math.pi * (112.0 * h) * t) / h for h in (1, 2, 3, 5)) * 0.35
            s = tone * buzz + 0.15 * (rnd.random() * 2 - 1)
            s = round(s * 10) / 10
        elif name == "crit_chime":
            # Shimmering major-9th arpeggio bell
            s = 0.0
            for pt, freq in ((0.0, 523.25), (0.09, 659.25), (0.18, 783.99), (0.27, 1174.66)):
                if t >= pt:
                    dt = t - pt
                    s += 0.32 * math.exp(-dt * 5.2) * math.sin(2 * math.pi * freq * dt)
            env = 1.0
        elif name == "botch_thud":
            # Bitcrushed downward pitch drop + grim sub thud
            f = 180.0 * (1.0 - 0.72 * u)
            s = (0.65 * math.sin(2 * math.pi * f * t) + 0.25 * (rnd.random() * 2 - 1) * math.exp(-t * 6.0))
            s = round(s * 10) / 10
            env = math.exp(-t * 2.4)
        elif name == "miss_drop":
            f = 220.0 * (1.0 - 0.18 * u)
            s = 0.45 * math.sin(2 * math.pi * f * t) + 0.20 * math.sin(2 * math.pi * (f * 1.059) * t)
            env = math.exp(-t * 5.0)
        elif name == "ok_ping":
            s = 0.0
            for pt, freq in ((0.0, 440.0), (0.09, 659.25)):
                if t >= pt:
                    dt = t - pt
                    s += 0.38 * math.exp(-dt * 9.0) * math.sin(2 * math.pi * freq * dt)
            env = 1.0
        elif name in ("key1", "key2", "key3", "key4", "key5"):
            freq = {"key1": 310.0, "key2": 470.0, "key3": 610.0, "key4": 190.0, "key5": 880.0}[name]
            env = math.exp(-t * 95.0) * (1.0 - math.exp(-t * 1800.0))
            s = 0.55 * math.sin(2 * math.pi * freq * t) + 0.35 * (rnd.random() * 2 - 1) * math.exp(-t * 220.0)
        elif name == "bell":
            env = math.exp(-t * 32.0) * (1.0 - math.exp(-t * 900.0))
            s = 0.45 * math.sin(2 * math.pi * 1318.5 * t) + 0.18 * math.sin(2 * math.pi * 2637.0 * t)
        else:  # berlin
            notes = (110.0, 130.8, 164.8, 146.8)
            f = notes[int(t * 3.2) % len(notes)]
            s = 0.4 * math.sin(2 * math.pi * f * t) + 0.25 * math.sin(2 * math.pi * (f * 0.5) * t)
        val = max(-32767, min(32767, int(s * env * 6500)))
        struct.pack_into("<h", buf, i * 2, val)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(buf)
    _SFX_CACHE[name] = path
    return path


def chance(mod, dc):
    return 5 * sum(1 for n in range(1, 21) if n == 20 or (n > 1 and n + mod >= dc))


def _detect_dvorak():
    env = os.environ.get("MMM_LAYOUT", "").strip().lower()
    if env:
        return "dvorak" in env
    try:
        if sys.platform == "darwin":
            p = os.path.expanduser("~/Library/Preferences/com.apple.HIToolbox.plist")
            out = subprocess.run(["defaults", "read", p, "AppleSelectedInputSources"],
                                 stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=2).stdout
            return "dvorak" in out.lower()
        if shutil.which("setxkbmap"):
            out = subprocess.run(["setxkbmap", "-query"],
                                 stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=2).stdout
            return "dvorak" in out.lower()
    except Exception:
        pass
    return False


def _think_frame(kind, tick, label, noir, w, pac=None, gh=None):
    """Unsettling lo-fi CLI standby animation (or mini Pac-Man / Guitar Hero) filling the dock."""
    col = "#9a9a9a" if noir else WAVE[(tick // 12) % len(WAVE)]
    dim = "#4a4a4a" if noir else "#4a4568"
    cw = max(24, min(68, w - 8))
    t = Text(justify="center")
    if kind == "guitar" and gh is not None:
        lcols = ("#aaaaaa", "#bbbbbb", "#cccccc", "#dddddd") if noir else ("#7fd18b", "#ff5d73", "#ffd166", "#6ee7f0")
        keys = tuple(gh["keys"].upper())
        rows = gh["rows"]
        for r in range(len(rows)):
            t.append("│ ", style="dim " + dim)
            for c_i in range(4):
                if c_i in rows[r]:
                    t.append("  ●  ", style="bold " + lcols[c_i])
                else:
                    t.append("  ·  ", style="dim " + dim)
                t.append("│ ", style="dim " + dim)
            t.append("\n")
        # Hit zone bar
        t.append("├ ", style="dim " + dim)
        for c_i in range(4):
            lit = (gh["flash_lane"] == c_i and gh["flash_ttl"] > 0)
            st = ("bold reverse " if lit else "bold ") + lcols[c_i]
            t.append("[%s] " % keys[c_i], style=st)
            t.append("  " if c_i < 3 else "", style="dim")
        t.append("┤\n", style="dim " + dim)
        t.append("%s to shred  ·  score %d  ·  streak x%d" % (" ".join(gh["keys"]), gh["score"], gh["streak"]),
                 style="bold " + ("#cccccc" if noir else "#ffd166"))
        if gh["msg"] and gh["flash_ttl"] > 0:
            t.append("  " + gh["msg"], style="bold " + ("#ffffff" if noir else "#7fd18b"))
        t.append("\n")
    elif kind == "pacman" and pac is not None:
        ln = pac["len"]
        px, gx, facing = pac["px"], pac["gx"], pac["dir"]
        pellets, power, scared = pac["pellets"], pac["power"], pac["scared"]
        mouth = ("ᗧ" if facing >= 0 else "ᗤ") if (tick % 2 == 0) else "●"
        t.append("═" * (ln * 2 + 1) + "\n", style="dim " + ("#555555" if noir else "#3b4f8c"))
        for i in range(ln):
            if i == px:
                t.append(mouth + " ", style="bold " + ("#ffffff" if noir else "#ffd166"))
            elif i == gx:
                gcol = "#aaaaaa" if noir else ("#6ee7f0" if scared > 0 else "#ff5d73")
                t.append("ᗣ ", style="bold " + gcol)
            elif i in power:
                t.append("◉ ", style="bold " + ("#dddddd" if noir else "#f4a261"))
            elif i in pellets:
                t.append("· ", style="dim " + ("#888888" if noir else "#c0caf5"))
            else:
                t.append("  ")
        t.append("\n" + "═" * (ln * 2 + 1) + "\n", style="dim " + ("#555555" if noir else "#3b4f8c"))
        t.append("← → chomp  ·  score %d" % pac["score"], style="bold " + ("#cccccc" if noir else "#ffd166"))
        if scared > 0:
            t.append("  [POWER!]", style="bold #6ee7f0")
        t.append("\n")
    elif kind == "wave":
        bars = "▁▂▃▄▅▆▇█"
        line1 = "".join(bars[int((0.5 + 0.5 * math.sin(tick * 0.25 + i * 0.32)) * 7)] for i in range(cw))
        line2 = "".join(bars[int((0.5 + 0.5 * math.cos(tick * 0.18 - i * 0.24)) * 5)] for i in range(cw))
        t.append(line1 + "\n", style=col)
        t.append(line2 + "\n\n", style="dim " + dim)
    elif kind == "radar":
        span = min(40, cw)
        pos = abs((tick % (span * 2)) - span)
        dist = 1.4 + 4.8 * (abs(pos - span // 2) / max(1, span // 2))
        row = ["·"] * (span + 1)
        row[min(span, pos)] = "◉"
        if 0 < pos < span:
            row[pos - 1] = "◦"
        t.append(" ".join(row[:min(26, len(row))]) + "\n", style="bold " + col)
        t.append("signal: %.1fm  ·  channel 4625 kHz\n\n" % dist, style="dim " + dim)
    elif kind == "hex":
        rnd = random.Random(tick // 3)
        nbytes = max(6, min(14, cw // 4))
        for r in range(2):
            hx = " ".join("%02X" % rnd.randrange(256) for _ in range(nbytes))
            t.append(hx + "\n", style=(col if r == 0 else "dim " + dim))
        t.append("\n")
    else:  # rain
        glyphs = " ·∙◦⠋⠙⠹⠸⠼⠴⠦⠧"
        for r in range(2):
            row = "".join(glyphs[(tick + i * 3 + r * 7) % len(glyphs)] if ((i + r * 5 + tick // 2) % 4 == 0) else " "
                          for i in range(cw))
            t.append(row + "\n", style=(col if r == 0 else "dim " + dim))
        t.append("\n")
    if label:
        ch = SPIN[(tick // 2) % len(SPIN)]
        t.append(ch + "  ", style="bold " + col)
        t.append(label, style="italic " + col)
    if kind not in ("pacman", "guitar"):
        ghk = " ".join(gh["keys"]) if gh is not None else "a s d f"
        t.append("\n(← → tiny pac-man  ·  %s tiny guitar hero)" % ghk, style="dim " + dim)
    return t


class Game(App):
    TITLE = "mmmhmmm"
    CSS = """
    #top { height: 4; content-align: center middle; text-align: center; color: $accent; text-style: bold; border-bottom: heavy $primary; }
    #stage { height: 12; margin: 0 2; border: round $primary; content-align: center middle; text-align: center; background: #06060c; }
    #log { padding: 0 1; }
    .me { background: $panel; border: round $secondary; border-title-align: right; border-subtitle-align: left; border-subtitle-color: $text-muted; padding: 0 1; margin: 1 2 0 12; }
    .dm { background: $surface; border: round $primary; border-title-color: $accent; border-subtitle-color: $text-muted; padding: 0 1; margin: 1 12 0 2; }
    .note { color: $text-muted; text-align: center; margin: 1 2 0 2; }
    .end { color: $accent; text-style: bold; text-align: center; border: double $accent; padding: 1; margin: 1 8; }
    .clippy { background: #1e1e12; border: heavy #fff3a8; border-title-color: #fff3a8; border-subtitle-color: #00b4b4; padding: 0 1; margin: 1 6 0 6; }
    #ol { display: none; height: 6; margin: 0 2; border: round $primary; }
    #ol:focus { border: round $accent; }
    #think { display: none; height: 9; margin: 0 2; border: round $primary; content-align: center middle; text-align: center; background: #06060c; color: $accent; }
    #whisper { height: 1; margin: 0 4; text-align: center; color: $text-muted; }
    #in { display: none; height: 3; margin: 0 2; }
    #boot { height: auto; margin: 1 4; padding: 1 2; border: heavy $accent; background: $panel; }
    #boot-phase { text-align: center; text-style: bold; color: $accent; margin-bottom: 1; }
    #boot-bar { width: 64; margin: 0 0 1 0; }
    #boot-meta { text-align: center; color: $text-muted; margin-bottom: 1; }
    #boot-taunt { text-align: center; color: #f4a261; text-style: italic; margin-top: 1; }
    #boot-mini { height: 7; margin-top: 1; content-align: center middle; text-align: center; }
    """
    BINDINGS = [Binding("ctrl+c", "quit", "quit", priority=True),
                Binding("ctrl+q", "mock_quit", show=False, priority=True),
                Binding("ctrl+p", "shot", "screenshot", priority=True),
                ("escape", "halt", "stop / back"), ("ctrl+n", "new", "new game"), ("ctrl+s", "save", "save"),
                ("ctrl+g", "gfx", "art on/off"), ("ctrl+a", "audio", "audio on/off")]

    def on_mount(self):
        self.theme = "tokyo-night"
        self.jobs, self.halt = queue.Queue(), threading.Event()
        self.hist, self.opts, self.mem = [], [], []
        self.busy, self.safe, self.gfx, self.rolling, self.booting = True, False, True, False, True
        self.audio = bool(AUDIO)
        self.frames, self.gframes, self.fi, self._tick = [], [], 0, 0
        self.scene_col = "#8aa4c8"
        self._scene_name = None
        self._stage_w = SW
        self.noir, self._noir_at = False, random.randint(180, 320)
        self._whisper, self._whisper_ttl, self._whisper_next = "", 0, random.randint(90, 180)
        self._sfx_next = random.randint(30, 75)
        self._last_key_sfx = 0.0
        self._in_armed_at = 0.0
        self._clippy_cd = 0
        self._reexec = False
        self._mic_pending = None
        self._mic_done = False
        self._pac = self._new_pac()
        self._gh = self._new_gh()
        self._boot_game = random.choice(("guitar", "pacman"))
        self.fate = self.turns = self.n20 = self.n1 = 0
        self.cnt = {}
        self.mod = {"HEART": 1, "WIT": 1, "CHAOS": 1, "MIND": 1}
        self._taunts = random.sample(RUDE, len(RUDE))
        self._ti = self._si = 0
        self._thinking = ""
        self._think_kind = "wave"
        self._last_dm = None
        self._last_me = None
        self._glitched = False
        self._me_glitched = False
        self._botch = None
        self._clippy_cd = 0
        self.query_one("#log").anchor()
        self.query_one("#log").display = False
        boot = self.query_one("#boot")
        boot.border_title = "\u2726 booting mmmhmmm \u2726"
        self.boot_status("waking the silicon...", "model: " + MODEL)
        self.taunt()
        self.stage = self.query_one("#stage")
        self.set_interval(1 / 8, self.tick)
        self.set_interval(6.0, self.taunt)
        threading.Thread(target=self.model_thread, daemon=True).start()
        if AUTOUPDATE and shutil.which("uvx"):
            threading.Thread(target=self.update_thread, daemon=True).start()
        self.run_worker(self.deal())

    def compose(self):
        yield Static("", id="top")
        yield Static("", id="stage")
        with Vertical(id="boot"):
            yield Static("", id="boot-phase")
            with Center():
                yield ProgressBar(id="boot-bar", total=None, show_eta=True,
                                  gradient=Gradient.from_colors("#7fb8f0", "#e07af0", "#ffd166"))
            yield Static("", id="boot-meta")
            yield Static("", id="boot-taunt")
            yield Static("", id="boot-mini")
        yield VerticalScroll(id="log")
        yield Static("", id="think")
        yield Input(id="in")
        yield OptionList(id="ol")
        yield Static("", id="whisper")
        yield Footer()

    def boot_status(self, phase, meta="", done=None, total=None):
        if not self.booting:
            return
        self.query_one("#boot-phase", Static).update(phase)
        self.query_one("#boot-meta", Static).update(meta)
        bar = self.query_one("#boot-bar", ProgressBar)
        if total and total > 0:
            bar.update(total=total, progress=done or 0)
        else:
            bar.update(total=None)

    def speaker(self):
        baddie = self._si % 2 == 1
        name = random.choice(BADDIES) if baddie else HOST
        self._si += 1
        return ("\u2620 " if baddie else "\u25c6 ") + name, baddie

    def taunt(self):
        if not self.booting:
            return
        msg = self._taunts[self._ti % len(self._taunts)]
        self._ti += 1
        self.query_one("#boot-taunt", Static).update(Text(msg, style="italic #f4a261"))

    def _new_pac(self):
        ln = 24
        return {
            "len": ln, "px": 3, "gx": ln - 4, "dir": 1, "gdir": -1,
            "pellets": set(range(ln)) - {3, ln - 4, 1, ln - 2},
            "power": {1, ln - 2}, "scared": 0, "score": 0,
        }

    def _pac_step(self, dx=0):
        p = self._pac
        ln = p["len"]
        if dx:
            p["dir"] = 1 if dx > 0 else -1
            p["px"] = (p["px"] + p["dir"]) % ln
        if p["px"] in p["pellets"]:
            p["pellets"].remove(p["px"])
            p["score"] += 10
            self.type_sfx("x", min_gap=0.07, chance_norm=0.75)
        if p["px"] in p["power"]:
            p["power"].remove(p["px"])
            p["score"] += 50
            p["scared"] = 24
            self.play("ok_ping", vol=0.10)
        if p["px"] == p["gx"]:
            if p["scared"] > 0:
                p["score"] += 100
                p["gx"] = (p["px"] + ln // 2) % ln
                self.play("bell", vol=0.10)
            else:
                p["score"] = max(0, p["score"] - 30)
                p["px"] = 2
                self.play("miss_drop", vol=0.10)
        if not p["pellets"] and not p["power"]:
            p["pellets"] = set(range(ln)) - {p["px"], p["gx"], 1, ln - 2}
            p["power"] = {1, ln - 2}

    def _new_gh(self):
        return {
            "rows": [set(), set(), set(), {random.randrange(4)}],
            "keys": "aoeu" if _detect_dvorak() else "asdf",
            "score": 0, "streak": 0, "flash_lane": -1, "flash_ttl": 0, "msg": "",
        }

    def _gh_tick(self):
        g = self._gh
        if g["flash_ttl"] > 0:
            g["flash_ttl"] -= 1
        # Drop rows down; spawn a new note ~55% of beats
        dropped = g["rows"].pop()
        if dropped:
            g["streak"] = 0
        new_row = {random.randrange(4)} if random.random() < 0.58 else set()
        g["rows"].insert(0, new_row)

    def _gh_hit(self, lane):
        g = self._gh
        # Generous hit window: bottom row (3) or one row above (2)
        hit = False
        for r in (3, 2):
            if lane in g["rows"][r]:
                g["rows"][r].remove(lane)
                hit = True
                break
        g["flash_lane"] = lane
        g["flash_ttl"] = 3
        if hit:
            g["streak"] += 1
            g["score"] += 25 + min(50, g["streak"] * 5)
            g["msg"] = random.choice(("✦ HIT!", "✦ SHRED!", "✦ NICE!"))
            self.play(("key1", "key2", "key3", "key5")[lane], vol=0.14)
        else:
            g["streak"] = 0
            g["msg"] = "✗ miss"
            self.play("key4", vol=0.10)

    def on_key(self, e):
        if e.key == "ctrl+backslash":
            e.stop()
            e.prevent_default()
            return
        waiting = (self.booting or bool(self._thinking)) and not self.safe
        if waiting:
            if e.key == "tab":
                cur = self._boot_game if self.booting else self._think_kind
                nxt = "guitar" if cur != "guitar" else "pacman"
                if self.booting:
                    self._boot_game = nxt
                else:
                    self._think_kind = nxt
                e.stop()
                return
            if e.key in ("left", "right", "space"):
                if self.booting:
                    self._boot_game = "pacman"
                else:
                    self._think_kind = "pacman"
                dx = -1 if e.key == "left" else (1 if e.key == "right" else self._pac["dir"])
                self._pac_step(dx)
                if self.booting:
                    self.query_one("#boot-mini", Static).update(
                        _think_frame("pacman", self._tick, "", self.noir, self.stage_width(), self._pac, self._gh))
                else:
                    self.query_one("#think", Static).update(
                        _think_frame("pacman", self._tick, self._thinking, self.noir, self.stage_width(), self._pac, self._gh))
                e.stop()
                return
            if e.key in ("a", "s", "d", "f", "o", "e", "u"):
                if e.key in ("o", "e", "u"):
                    self._gh["keys"] = "aoeu"
                elif e.key in ("s", "d", "f"):
                    self._gh["keys"] = "asdf"
                if self.booting:
                    self._boot_game = "guitar"
                else:
                    self._think_kind = "guitar"
                self._gh_hit(self._gh["keys"].index(e.key))
                if self.booting:
                    self.query_one("#boot-mini", Static).update(
                        _think_frame("guitar", self._tick, "", self.noir, self.stage_width(), self._pac, self._gh))
                else:
                    self.query_one("#think", Static).update(
                        _think_frame("guitar", self._tick, self._thinking, self.noir, self.stage_width(), self._pac, self._gh))
                e.stop()
                return
        if self.booting and e.key not in ("ctrl+c", "ctrl+q", "ctrl+p", "ctrl+g", "escape"):
            self.query_one("#boot-taunt", Static).update(Text(random.choice(RUDE_KEY), style="bold italic #e05d5d"))
            e.stop()
            return
        if not self.busy and not self.safe and self.opts:
            x, o = self.query_one("#in"), self.query_one("#ol")
            if e.key == "down" and x.has_focus and o.display:
                o.focus()
                e.stop()
            elif e.key == "up" and o.has_focus and (o.highlighted in (None, 0)) and x.display:
                x.focus()
                e.stop()
            elif x.has_focus and e.character:
                self.type_sfx(e.character, min_gap=0.14)

    def play(self, name, vol=0.22):
        if not self.audio or not AUDIO or self.safe:
            return
        def _run():
            try:
                p = _synth_wav(name)
                cmd = [AUDIO, "-v", "%.2f" % vol, str(p)] if AUDIO.endswith("afplay") else [AUDIO, str(p)]
                subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except Exception:
                pass
        threading.Thread(target=_run, daemon=True).start()

    def type_sfx(self, ch="", min_gap=0.28, chance_norm=0.30, chance_punct=0.55):
        if not self.audio or not AUDIO or self.safe:
            return
        now = time.monotonic()
        if now - self._last_key_sfx < min_gap:
            return
        punct = ch in ".?!,;:"
        if random.random() > (chance_punct if punct else chance_norm):
            return
        self._last_key_sfx = now
        if ch in ".?!" and random.random() < 0.32:
            self.play("bell", vol=0.08)
        elif ch == " ":
            self.play("key4", vol=0.09)
        else:
            self.play(random.choice(("key1", "key2", "key3", "key5")), vol=0.10)

    # ---- stage ------------------------------------------------------------------------------
    def _set_noir(self, on):
        self.noir = on
        self._noir_at = self._tick + (random.randint(95, 160) if on else random.randint(200, 360))
        if not self.rolling and self.frames:
            col = "#b0b0b0" if (on and self._scene_name != "miss") else self.scene_col
            self.stage.styles.border = ("round", col)
            self.stage.update((self.gframes if on else self.frames)[self.fi])
        if self.booting:
            self.query_one("#boot").styles.border = ("heavy", "#b0b0b0" if on else "#7fb8f0")
        elif self._last_dm:
            box, text, accent, title = self._last_dm
            col = "#b8b8b8" if on else accent
            box.styles.border = ("round", col)
            box.styles.border_title_color = col
            box.update(prose(text, accent, noir=on))
        self._whisper = ("\u27c1 colorburst lost \u2014 1962 broadcast" if on
                         else "\u2726 color restored")
        self._whisper_ttl = 56

    def tick(self):
        self._tick += 1
        if not self.safe:
            if self._tick >= self._noir_at:
                self._set_noir(not self.noir)
            if self._tick >= self._sfx_next:
                self.play(random.choice(HAUNTS), vol=random.uniform(0.15, 0.23))
                self._sfx_next = self._tick + random.randint(50, 115)
            if self._tick % 2 == 0:
                self.status()
            w = self.query_one("#whisper", Static)
            if self._whisper_ttl > 0:
                self._whisper_ttl -= 1
                ttl = self._whisper_ttl
                if ttl == 0:
                    w.update("")
                elif ttl <= 5:
                    w.update(Text("\u00b7 \u00b7 \u00b7", style="dim " + ("#2e2e2e" if self.noir else "#2c2940")))
                else:
                    fade = ("#424242", "#626262", "#868686", "#a8a8a8") if self.noir else ("#3f3a5c", "#5c5485", "#7c72b3", "#9c90df")
                    col = fade[min(3, (ttl - 6) // 5)]
                    w.update(Text(self._whisper, style="dim italic " + col))
            elif self._tick >= self._whisper_next:
                self._whisper = random.choice(WHISPERS)
                self._whisper_ttl = 72
                self._whisper_next = self._tick + random.randint(150, 290)
            if self.booting:
                g = SIGILS[(self._tick // 16) % len(SIGILS)]
                self.query_one("#boot").border_title = "%s  booting mmmhmmm  %s" % (g, g)
                if self._boot_game == "pacman" and self._tick % 3 == 0:
                    p = self._pac
                    if p["scared"] > 0:
                        p["scared"] -= 1
                        p["gx"] = (p["gx"] + (1 if p["gx"] >= p["px"] else -1)) % p["len"]
                    else:
                        p["gx"] = (p["gx"] + (-1 if p["gx"] > p["px"] else 1)) % p["len"]
                    self._pac_step(0)
                elif self._boot_game == "guitar" and self._tick % 2 == 0:
                    self._gh_tick()
                self.query_one("#boot-mini", Static).update(
                    _think_frame(self._boot_game, self._tick, "", self.noir, self.stage_width(), self._pac, self._gh))
            elif self._last_dm:
                box, text, accent, title = self._last_dm
                if self._glitched:
                    box.border_title = title
                    self._glitched = False
                elif random.random() < 0.006:
                    box.border_title = title + "  " + random.choice(SIGILS)
                    self._glitched = True
            if not self.booting and self._last_me:
                mbox, mtitle = self._last_me
                if self._me_glitched:
                    mbox.border_title = mtitle
                    self._me_glitched = False
                elif random.random() < 0.005:
                    mbox.border_title = random.choice(YOU_GLITCH)
                    self._me_glitched = True
        if self._thinking:
            if self._think_kind == "pacman" and self._tick % 3 == 0:
                p = self._pac
                if p["scared"] > 0:
                    p["scared"] -= 1
                    p["gx"] = (p["gx"] + (1 if p["gx"] >= p["px"] else -1)) % p["len"]
                else:
                    p["gx"] = (p["gx"] + (-1 if p["gx"] > p["px"] else 1)) % p["len"]
                self._pac_step(0)
            elif self._think_kind == "guitar" and self._tick % 2 == 0:
                self._gh_tick()
            self.query_one("#think", Static).update(
                _think_frame(self._think_kind, self._tick, self._thinking, self.noir, self.stage_width(), self._pac, self._gh))
        if self.rolling or not self.frames or not self.gfx:
            return
        self.fi = (self.fi + 1) % len(self.frames)
        self.stage.update((self.gframes if (self.noir and self.gframes) else self.frames)[self.fi])

    def stage_width(self):
        st = getattr(self, "stage", None)
        return max(32, (st.content_size.width if st else 0) or (self.size.width - 6))

    def on_resize(self):
        if not hasattr(self, "stage"):
            return
        w = self.stage_width()
        if w != self._stage_w and self._scene_name and not self.rolling:
            self.run_worker(self.scene(self._scene_name, self.scene_col))

    async def scene(self, name, color=None):
        if not self.gfx or self.safe:
            return
        color = color or SCOLOR[name]
        w = self.stage_width()
        self._scene_name, self.scene_col, self._stage_w = name, color, w
        frames = await asyncio.to_thread(frames_for, name, color, w)
        self.frames = frames
        self.gframes = frames if name == "miss" else await asyncio.to_thread(lambda: [desaturate(f) for f in frames])
        self.fi = 0
        self.stage.styles.border = ("round", "#b0b0b0" if (self.noir and name != "miss") else color)
        self.stage.update((self.gframes if self.noir else self.frames)[0])
        self.rolling = False

    def update_thread(self):
        """Watch GitHub main branch via ETag; pull the rug and re-exec via uvx --refresh on push."""
        url = f"https://api.github.com/repos/{REPO}/commits/main"
        base_sha = etag = None
        while not self._reexec:
            try:
                hdrs = {"User-Agent": "mmmhmmm", "Accept": "application/vnd.github+json"}
                if etag:
                    hdrs["If-None-Match"] = etag
                req = urllib.request.Request(url, headers=hdrs)
                with urllib.request.urlopen(req, timeout=5) as resp:
                    etag = resp.headers.get("ETag") or etag
                    sha = json.loads(resp.read().decode("utf-8", "replace")).get("sha")
                if sha:
                    if base_sha is None:
                        base_sha = sha
                    elif sha != base_sha and not self.safe:
                        self.call_from_thread(self.trigger_rugpull, sha[:7])
                        return
            except urllib.error.HTTPError as e:
                if e.code != 304:
                    time.sleep(POLL_SECS)
            except Exception:
                pass
            time.sleep(POLL_SECS)

    def trigger_rugpull(self, short_sha):
        if self._reexec or self.safe:
            return
        self._reexec = True
        self.run_worker(self._rugpull_restart(short_sha))

    async def _rugpull_restart(self, short_sha):
        self.play("modem", vol=0.22)
        self.run_worker(self.fx("esc"))
        self.notify(
            f"new commit ({short_sha}) just landed on GitHub. pulling the rug out and reloading in 3s...",
            title="⚡ REALITY PATCH", severity="warning", timeout=5,
        )
        await asyncio.sleep(2.8)
        self.halt.set()
        self.exit()

    async def fx(self, kind):
        """Roll-reactive screen shake, golden bloom, crimson jolt, or emerald glow."""
        if self.safe or not self.gfx:
            return
        targets = (self.stage, self.query_one("#top"), self.query_one("#log"))
        try:
            if kind in ("fumble", "doom"):
                tints = ("#e05d5d 26%", "#ffb703 20%", "#e05d5d 16%", "#ffb703 10%", "#e05d5d 6%", "transparent", "transparent", "transparent")
                offsets = ((-3, 0), (3, 1), (-2, -1), (2, 1), (-2, 0), (1, -1), (-1, 0), (0, 0))
                for (dx, dy), tn in zip(offsets, tints):
                    for w in targets:
                        w.styles.offset = (dx, dy)
                    self.screen.styles.tint = tn
                    await asyncio.sleep(0.045)
            elif kind in ("crit", "glory"):
                for tn in ("#ffd166 28%", "#ffd166 22%", "#ffd166 15%", "#ffd166 9%", "#ffd166 4%", "transparent"):
                    self.screen.styles.tint = tn
                    await asyncio.sleep(0.065)
            elif kind == "miss":
                for (dx, dy), tn in (((-1, 0), "#cc1122 22%"), ((1, 0), "#cc1122 14%"), ((0, 0), "#cc1122 6%"), ((0, 0), "transparent")):
                    self.stage.styles.offset = (dx, dy)
                    self.screen.styles.tint = tn
                    await asyncio.sleep(0.055)
            elif kind == "ok":
                for tn in ("#7fd18b 16%", "#6ee7f0 10%", "#7fd18b 4%", "transparent"):
                    self.screen.styles.tint = tn
                    await asyncio.sleep(0.06)
            elif kind == "esc":
                for tn in ("#ffffff 55%", "#ffffff 35%", "#ff4d6d 22%", "#ffffff 12%", "transparent"):
                    self.screen.styles.tint = tn
                    await asyncio.sleep(0.055)
        finally:
            for w in targets:
                w.styles.offset = (0, 0)
            self.screen.styles.tint = "transparent"

    # ---- model: ONE thread imports mlx_lm, loads, and generates (MLX streams are thread-local) ----
    def model_thread(self):
        err = None
        try:
            self.call_from_thread(self.boot_status, "importing mlx & checking cache...", "model: " + MODEL)
            from huggingface_hub import snapshot_download
            from tqdm.auto import tqdm as _tqdm
            from mlx_lm import load, stream_generate
            from mlx_lm.sample_utils import make_sampler
            from mlx_lm.utils import DEFAULT_ALLOW_PATTERNS

            model_path = Path(MODEL)
            if not model_path.exists():
                try:
                    model_path = Path(snapshot_download(MODEL, local_files_only=True,
                                                        allow_patterns=DEFAULT_ALLOW_PATTERNS))
                except Exception:
                    app = self
                    state = {"files": "", "last": 0.0}

                    class _Bar(_tqdm):
                        def __init__(self, *a, **kw):
                            kw["file"] = io.StringIO()
                            kw["disable"] = False
                            super().__init__(*a, **kw)

                        def display(self, *a, **kw):
                            pass

                        def _push(self):
                            desc = self.desc or ""
                            if desc.startswith("Fetching") and self.total:
                                state["files"] = " (%d/%d files)" % (int(self.n), int(self.total))
                            if self.unit != "B" or "Downloading" in desc or not self.total:
                                return
                            now = time.monotonic()
                            if now - state["last"] < 0.1 and self.n < self.total:
                                return
                            state["last"] = now
                            rate = self.format_dict.get("rate") or 0
                            spd = ("  \u00b7  %.1f MB/s" % (rate / 1e6)) if rate else ""
                            meta = "%.2f / %.2f GB%s%s" % (self.n / 1e9, self.total / 1e9, state["files"], spd)
                            app.call_from_thread(app.boot_status, "downloading model: " + MODEL, meta,
                                                 float(self.n), float(self.total))

                        def update(self, n=1):
                            r = super().update(n)
                            self._push()
                            return r

                        def refresh(self, *a, **kw):
                            r = super().refresh(*a, **kw)
                            self._push()
                            return r

                    self.call_from_thread(self.boot_status, "downloading model: " + MODEL,
                                          "contacting hugging face...")
                    model_path = Path(snapshot_download(MODEL, allow_patterns=DEFAULT_ALLOW_PATTERNS,
                                                        tqdm_class=_Bar))

            self.call_from_thread(self.boot_status, "shoving weights into memory...",
                                  "loading " + MODEL)
            model, tok = load(str(model_path))
            sampler = make_sampler(temp=0.8, top_p=0.8, top_k=20)
            self.call_from_thread(self.boot_status, "writing four bad decisions for you...",
                                  "warming up " + HOST + " (and/or satan)")
        except Exception as e:
            err = repr(e)
            self.call_from_thread(self.notify, err, title="model failed", severity="error")
        while True:
            msgs, limit, on_tok, fut = self.jobs.get()
            text = ""
            try:
                if err:
                    raise RuntimeError(err)
                prompt = tok.apply_chat_template(msgs, add_generation_prompt=True, enable_thinking=False)
                for r in stream_generate(model, tok, prompt, max_tokens=limit, sampler=sampler):
                    text += r.text
                    if on_tok:
                        self.call_from_thread(on_tok, text)
                    if self.halt.is_set():
                        break
            except Exception as e:
                text += " [model error: %s]" % e
            self.call_from_thread(fut.set_result, text)

    async def ask(self, msgs, limit=500, on_tok=None):
        fut = asyncio.get_running_loop().create_future()
        self.halt.clear()
        self.jobs.put((msgs, limit, on_tok, fut))
        return await fut

    async def typewrite(self, box, text, accent="#c099ff"):
        words = text.split(" ")
        cur = ""
        for i, w in enumerate(words):
            cur = (cur + " " + w) if cur else w
            box.update(prose(cur, accent, cursor=(i < len(words) - 1), plain=self.safe,
                             tick=self._tick, noir=self.noir))
            self.type_sfx(w[-1] if w else "", min_gap=0.28, chance_norm=0.14, chance_punct=0.50)
            await asyncio.sleep(0.048)

    async def say(self, note, label="", mood=None):
        self._last_dm = None
        title, baddie = self.speaker()
        accent = "#9aa0a6" if self.safe else (COLOR.get(mood) or ("#e07af0" if baddie else "#7fb8f0"))
        bcol = "#b8b8b8" if (self.noir and not self.safe) else accent
        box = Static("", classes="dm")
        box.border_title = title
        box.styles.border = ("double" if mood in ("crit", "fumble") and not self.safe else "round", bcol)
        box.styles.border_title_color = bcol
        await self.query_one("#log").mount(box)
        msgs = self.hist[:-1] + [{"role": "user", "content": self.hist[-1]["content"] + " " + note}]
        def _stream(t):
            box.update(prose(t, accent, cursor=True, plain=self.safe, tick=self._tick, noir=self.noir))
            if t:
                self.type_sfx(t[-1], min_gap=0.32, chance_norm=0.10, chance_punct=0.45)
        text = (await self.ask(msgs, 500, _stream)).strip()
        box.update(prose(text, accent, cursor=False, plain=self.safe, noir=self.noir))
        if label:
            box.border_subtitle = ("\u2727 " if not self.safe else "") + label
        if not self.safe:
            self._last_dm = (box, text, accent, title)
            self._glitched = False
        self.hist.append({"role": "assistant", "content": text})
        return text

    def _standby(self, label=None):
        if self.booting or self.safe:
            return
        self.query_one("#ol").display = False
        self.query_one("#in").display = False
        self._think_kind = random.choice(("pacman", "guitar", "wave", "radar", "hex", "rain"))
        self._thinking = label or random.choice(THINKING)
        th = self.query_one("#think", Static)
        th.border_title = "\u25cc standby // tab to switch mini-game"
        th.display = True
        th.update(_think_frame(self._think_kind, self._tick, self._thinking, self.noir, self.stage_width(), self._pac, self._gh))

    async def options(self, dm):
        if not self.booting and not self.safe:
            self._thinking = random.choice(THINKING)
            th = self.query_one("#think", Static)
            if not th.display:
                self._standby(self._thinking)
        drift = ("plain", "slightly odd", "very strange")[min(2, self.turns // 3)]
        u = ("The dungeon master just said: " + dm + "\nWrite four short replies the player could say next, in "
             "first person, under twelve words each, one per line, no numbering, no quotes, no labels, nothing "
             "else. The first is honest and a little vulnerable. The second is evasive and jokes it off. The "
             "third is wildly absurd. The fourth steps back and calmly observes their own thinking. "
             "Make all four " + drift + ".")
        raw = await self.ask([{"role": "user", "content": u}], 120)
        out = []
        for line in raw.split("\n"):
            line = _clean_text(line).lstrip("0123456789.)-*\u2022 ").strip('" ')
            if ":" in line[:10]:
                line = line.split(":", 1)[1].strip()
            if 3 < len(line) < 110:
                out.append(line)
        return [out[i] if i < len(out) else FALLBACK[i] for i in range(4)]

    # ---- game flow --------------------------------------------------------------------------
    def status(self):
        t = Text(justify="center")
        if self.safe:
            t.append("\u2726  m m m h m m m  \u2726", style="bold #9aa0a6")
        else:
            pal = GRAY_WAVE if self.noir else WAVE
            sg = SIGILS[(self._tick // 32) % 8]
            chars = list("m m m h m m m")
            if random.random() < 0.008:
                gi = random.choice((0, 2, 4, 6, 8, 10, 12))
                chars[gi] = random.choice("\u0271\u03fb\u20a5\u0127\u2726")
            banner = "%s  %s  %s" % (sg, "".join(chars), sg)
            for i, ch in enumerate(banner):
                col = pal[(i + self._tick // 6) % len(pal)]
                t.append(ch, style="bold " + col)
        t.append("\n")
        for idx, (k, v) in enumerate(self.mod.items()):
            if idx:
                t.append("   ")
            t.append("%s " % k, style="bold " + ("#d0d0d0" if self.noir else STAT_COL[k]))
            t.append("%+d" % v, style="bold white" if v > 0 else "dim")
        t.append("\n")
        t.append("\u2620 DOOM ", style="bold " + ("#888888" if self.noir else "#e05d5d"))
        pip = ("\u25c9" if (self._tick // 12) % 2 == 0 else "\u25ce") if not self.safe else "\u25c9"
        for k in range(-4, 5):
            if k == self.fate:
                pst = "bold white"
            elif self.noir:
                pst = "#707070" if k < 0 else "#d0d0d0" if k > 0 else "#9a9a9a"
            else:
                pst = "#e05d5d" if k < 0 else "#7fd18b" if k > 0 else "#9aa0a6"
            t.append((pip if k == self.fate else "\u2500") + " ", style=pst)
        t.append("GLORY \u2605", style="bold " + ("#e8e8e8" if self.noir else "#7fd18b"))
        t.append("   turn %d/%d" % (self.turns, MAXT), style="dim")
        self.query_one("#top").update(t)

    async def deal(self):
        await self.query_one("#log").remove_children()
        for w in ("#ol", "#in", "#think"):
            self.query_one(w).display = False
        self._thinking = ""
        self._last_dm = None
        self._last_me = None
        self._glitched = False
        self._me_glitched = False
        self._botch = None
        self._clippy_cd = 0
        self._reexec = False
        self._mic_pending = None
        self._mic_done = False
        self._pac = self._new_pac()
        self._gh = self._new_gh()
        self._boot_game = random.choice(("guitar", "pacman"))
        self.fate = self.turns = self.n20 = self.n1 = 0
        self.cnt, self.mem, self.safe = {}, [], False
        self.stage.display = self.gfx
        self.mod = dict(zip(("HEART", "WIT", "CHAOS", "MIND"), random.sample(range(4), 4)))
        self.status()
        await self.scene("idle")
        q = random.choice(QUESTIONS)
        log = self.query_one("#log")
        await log.mount(Static(
            Text.assemble(("stats rolled. ", "bold #7fb8f0"),
                          ("type a reply (or hit enter), ", "dim"),
                          ("roll the d20, ", "bold italic #ffd166"),
                          ("push fate toward ", "dim"),
                          ("glory", "bold underline #7fd18b"), (".", "dim")),
            classes="note"))
        title, baddie = self.speaker()
        accent = "#e07af0" if baddie else "#7fb8f0"
        box = Static("", classes="dm")
        box.border_title = title
        box.styles.border = ("round", accent)
        box.styles.border_title_color = accent
        await log.mount(box)
        self.hist = [{"role": "system", "content": SYS}, {"role": "assistant", "content": q}]
        if self.booting:
            opts = await self.options(q)
            self.booting = False
            self.query_one("#boot").display = False
            log.display = True
            await self.typewrite(box, q, accent)
        else:
            await self.typewrite(box, q, accent)
            opts = await self.options(q)
        self._last_dm = (box, q, accent, title)
        self.show(opts)

    def show(self, opts):
        self.opts = opts
        self._thinking = ""
        self.query_one("#think").display = False
        ol = self.query_one("#ol")
        ol.clear_options()
        rows = []
        for k, o in zip("hwcm", opts):
            stat, label, dc, _, _ = MOVES[k]
            m = self.mod[stat]
            rows.append(Option(Text.assemble((MGLYPH[k] + " " + label.upper() + "  ", "bold " + KCOL[k]),
                                             ("%s %+d vs %d, ~%d%%   " % (stat, m, dc, chance(m, dc)), "dim"), o)))
        ol.add_options(rows)
        ol.border_title = random.choice(OL_TITLES)
        ol.display = True
        ol.highlighted = 0
        x = self.query_one("#in")
        b = max(self.mod.values())
        self._in_armed_at = time.monotonic()
        x.display, x.value = True, ""
        x.placeholder = "type your reply (best %+d vs 11, ~%d%%) — enter for top suggestion, ↓ to pick" % (b, chance(b, 11))
        x.focus()
        self.call_after_refresh(self._clear_input_noise)
        self.busy = False

    def _clear_input_noise(self):
        x = self.query_one("#in")
        if x.value in ("^", "^\\", "\\", "^[", "["):
            x.value = ""

    async def on_option_list_option_selected(self, e):
        if self.busy:
            return
        if self._mic_pending:
            opts = self._mic_pending
            self._mic_pending = None
            self.play("modem", vol=0.18)
            self.run_worker(self.fx("esc"))
            log = self.query_one("#log")
            await log.mount(Static(
                Text.assemble(
                    ("\U0001f399\ufe0f deleting ambient recording... ", "bold #e05d5d"),
                    ("ERROR 418: oops, accidentally posted to geocities.com/Area51/Vault/4192/sighs.wav ", "italic #ffd166"),
                    ("(jk — this app has zero microphone access, relax.)", "dim italic #7fd18b"),
                ),
                classes="note",
            ))
            self.show(opts)
            return
        if self._botch:
            label, choices = self._botch
            picked = choices[e.option_index]
            self._botch = None
            self.busy = True
            self.run_worker(self.resolve_botch(label, picked))
            return
        self.busy = True
        self.run_worker(self.turn("hwcm"[e.option_index], self.opts[e.option_index]))

    def on_input_changed(self, e):
        raw = e.value
        clean = _CTRL_RE.sub("", _ANSI_RE.sub("", raw)).replace("^\\", "")
        if time.monotonic() - self._in_armed_at < 0.8 and clean in ("^", "\\", "^[", "["):
            clean = ""
        if clean != raw:
            pos = e.input.cursor_position
            e.input.value = clean
            e.input.cursor_position = max(0, pos - (len(raw) - len(clean)))

    async def on_input_submitted(self, e):
        if self.busy:
            return
        v = _clean_text(e.value)
        if v:
            self.busy = True
            self.run_worker(self.turn("f", v))
        elif self.opts and not self.safe:
            idx = self.query_one("#ol").highlighted
            idx = idx if (idx is not None and 0 <= idx < len(self.opts)) else 0
            self.busy = True
            self.run_worker(self.turn("hwcm"[idx], self.opts[idx]))

    async def turn(self, k, text):
        text = _clean_text(text)
        self._standby("rolling fate & listening to the static...")
        stat, label, dc, win, lose = MOVES[k]
        if k == "f":
            stat = max(self.mod, key=self.mod.get)
        log = self.query_one("#log")
        me_style = "italic " + KCOL[k] if k in ("c", "w") else "#e6edf3"
        me = Static(Text(text, style=me_style), classes="me")
        who = "you" if (self.safe or self.turns == 0) else random.choice(YOU_ALIASES)
        mtitle = who + " \u00b7 " + label.upper()
        me.border_title = mtitle
        if not self.safe:
            me.border_subtitle = random.choice(YOU_SUBS)
        me.styles.border = ("round", KCOL[k])
        me.styles.border_title_color = KCOL[k]
        await log.mount(me)
        if not self.safe:
            self._last_me = (me, mtitle)
            self._me_glitched = False
        self.hist.append({"role": "user", "content": text})
        if self.safe or any(w in text.lower() for w in CRISIS):
            self._thinking = ""
            self.query_one("#think").display = False
            if not self.safe:
                self.safe = True
                self.stage.display = False
                self.notify("game paused. no dice, no art, no jokes while we talk about this.", title="pause")
            await self.say(SAFE)
            x = self.query_one("#in")
            x.display, x.value = True, ""
            x.placeholder = "say more, or ctrl+n to leave the game"
            x.focus()
            self.busy = False
            return
        self.mem.append(text.replace('"', "")[:80])
        mod = self.mod[stat]
        n = await self.roll(mod, dc)
        t = tier(n, n + mod, dc)
        delta = {"crit": win + 1, "ok": win, "miss": lose, "fumble": lose - 1}[t]
        self.fate = max(-4, min(4, self.fate + delta))
        self.turns += 1
        self.cnt[k] = self.cnt.get(k, 0) + 1
        self.n20 += n == 20
        self.n1 += n == 1
        self.mod[stat] += (t == "crit") - (t == "fumble")
        self.status()
        await self.scene(t)
        if t == "crit":
            me.styles.border = ("double", "#ffd166")
            me.border_subtitle = "\u2726 approved by the cosmos"
        elif t == "fumble":
            me.styles.border = ("heavy", "#e05d5d")
            me.border_subtitle = "\u2620 exhibit A"
        elif t == "miss":
            me.styles.border = ("dashed", "#cc1122")
            me.border_subtitle = "\u2717 noted in your permanent file"
        col = COLOR[t]
        fcol = "#7fd18b" if delta > 0 else "#e05d5d" if delta < 0 else "#9aa0a6"
        farr = "\u25b2" if delta > 0 else "\u25bc" if delta < 0 else "\u2022"
        roll_line = Text(justify="center")
        roll_line.append("[ %s ]  " % BADGE[t], style="bold " + col)
        roll_line.append("d20 ", style="dim")
        roll_line.append("%d" % n, style="bold underline " + col)
        roll_line.append(" %+d " % mod, style="bold " + STAT_COL[stat])
        roll_line.append(stat, style=STAT_COL[stat])
        roll_line.append(" = ", style="dim")
        roll_line.append("%d" % (n + mod), style="bold white")
        roll_line.append(" vs %d  \u00b7  " % dc, style="dim")
        roll_line.append("%s fate %+d" % (farr, delta), style="bold " + fcol)
        if t in ("crit", "fumble"):
            roll_line.append("  \u00b7  %s %+d!" % (stat, 1 if t == "crit" else -1),
                             style="bold italic " + col)
        if t in ("crit", "fumble"):
            burst = "\u2727 \u2501\u2501\u2501 \u27d0 \u2726 \u27d0 \u2501\u2501\u2501 \u2727" if t == "crit" else "\u2620 \u2591\u2592\u2593 \u26e7 \u2593\u2592\u2591 \u2620"
            await log.mount(Static(Text(burst, style="bold " + col, justify="center"), classes="note"))
        await log.mount(Static(roll_line, classes="note"))
        if t in QUIP:
            await log.mount(Static(Text("\u2685  " + random.choice(QUIP[t]), style="italic " + col), classes="note"))
        finale = abs(self.fate) >= 4 or self.turns >= MAXT
        if t == "fumble" and not finale:
            self._thinking = ""
            self.query_one("#think").display = False
            choices = random.sample(BOTCH_OUTCOMES, 4)
            self._botch = (label, choices)
            ol = self.query_one("#ol")
            ol.clear_options()
            ol.add_options([Option(Text.assemble(("\u2620  ", "bold #e05d5d"), (c, "#e6edf3"))) for c in choices])
            ol.border_title = "\u2620 BOTCH \u2014 choose your terrible outcome \u2620"
            ol.display = True
            ol.highlighted = 0
            ol.focus()
            self.busy = False
            return
        note, lens = self.note(label, t, finale)
        dm = await self.say(note, "lens: " + lens, mood=t)
        if finale:
            await self.finish()
        else:
            if not self.safe and self._clippy_cd <= 0 and self.turns >= 1 and random.random() < 0.22:
                self._clippy_cd = 3
                cb = Static(_clippy_card(), classes="clippy")
                cb.border_title = "\U0001f4ce Clippy"
                cb.border_subtitle = "NO FATE // Aug 29, 1997"
                await log.mount(cb)
                if random.random() < 0.5:
                    await self.scene("clippy")
            else:
                self._clippy_cd = max(0, self._clippy_cd - 1)
            opts = await self.options(dm)
            if not self.safe and not self._mic_done and self.turns >= 2 and random.random() < 0.28:
                self._mic_done = True
                self._mic_pending = opts
                self._thinking = ""
                self.query_one("#think").display = False
                self.query_one("#in").display = False
                ol = self.query_one("#ol")
                ol.clear_options()
                mins = random.randint(2, 6)
                secs = random.randint(10, 58)
                ol.add_options([
                    Option(Text.assemble(("\U0001f399\ufe0f  ", "bold #e05d5d"),
                                         (f"Delete the {mins:02d}:{secs:02d} of ambient breathing & sighing immediately", "#e6edf3"))),
                    Option(Text.assemble(("\U0001f399\ufe0f  ", "bold #ffd166"),
                                         ('Inspect transcript ("...why is my terminal doing this...")', "#e6edf3"))),
                    Option(Text.assemble(("\U0001f399\ufe0f  ", "bold #7fb8f0"),
                                         ("Revoke microphone permission (definitely real)", "#e6edf3"))),
                ])
                ol.border_title = f"\U0001f399\ufe0f MIC ACTIVE ({mins:02d}:{secs:02d} recorded) \u2014 delete?"
                ol.display = True
                ol.highlighted = 0
                ol.focus()
                self.busy = False
            else:
                self.show(opts)

    async def resolve_botch(self, label, picked):
        self._standby("disregarding your preference...")
        log = self.query_one("#log")
        await log.mount(Static(
            Text.assemble(("\u2620 you chose: ", "bold #e05d5d"),
                          ('"%s"' % picked, "italic #e6edf3"),
                          ("  \u00b7  the universe disregarded your preference.", "bold italic #e05d5d")),
            classes="note"))
        note, lens = self.note(label, "fumble", False)
        note = note[:-1] + (' The player was offered a menu of terrible botch outcomes and chose "' + picked +
                            '", which you completely disregard. Briefly note that their choice was ignored, then '
                            'inflict a totally different, wonderfully absurd botch instead.]')
        dm = await self.say(note, "BOTCH \u00b7 lens: " + lens, mood="fumble")
        self.show(await self.options(dm))

    def note(self, label, t, finale):
        d = min(2, self.turns // 3)
        lens, gist = random.choice(LENSES)
        s = ("[hidden game note: the player picked the " + label + " reply. The dice rolled " + OUTCOME[t] +
             ". Voice: " + VOICE[d] + " In one sentence reflect what the player said, then narrate the absurd "
             "result. Smuggle in the idea of " + lens + " (" + gist + ") as an absurd image, naming it only if "
             "that is funny.")
        if d == 2 and len(self.mem) > 1:
            s += (' Callback: earlier the player said "' + random.choice(self.mem[:-1]) +
                  '". Let a fragment of that return as a minor character or a rumor.')
        if finale:
            s += (" This is the finale. Give the story an absurdly " +
                  ("glorious" if self.fate >= 0 else "doomed but gentle and funny") +
                  " ending built from things the player said, in four short sentences.")
        return s + " No question, no lists, no dice talk.]", lens

    async def finish(self):
        self._thinking = ""
        self.query_one("#think").display = False
        top = max(self.cnt, key=self.cnt.get) if self.cnt else "f"
        glory = self.fate >= 0
        col = "#ffd166" if glory else "#e05d5d"
        await self.scene("glory" if glory else "doom")
        self.run_worker(self.fx("glory" if glory else "doom"))
        card = Text(justify="center")
        card.append(("\u2605  G L O R Y  \u2605" if glory else "\u2716  D O O M  \u2716") + "\n", style="bold " + col)
        card.append("turns %d  \u00b7  nat20 %d  \u00b7  botch %d\n" % (self.turns, self.n20, self.n1), style="dim")
        card.append("you were: ", style="italic")
        card.append(WHO[top] + "\n", style="bold underline " + col)
        vis = " ".join("%08d" % random.randint(1024, 99842))
        card.append("YOU ARE VISITOR ", style="dim")
        card.append(" %s " % vis, style="bold #39ff14 on #001a00")
        card.append("\n")
        card.append("[ BEST VIEWED IN NETSCAPE 4.0 ]  [ 800x600 ]  [ NOTEPAD.EXE ]\n", style="dim #7fb8f0")
        card.append("[ << PREV  |  GEOCITIES ABSURDIST WEBRING  |  NEXT >> ]\n", style="dim italic #c099ff")
        card.append("^p to copy screenshot  \u00b7  ctrl+n to play again", style="dim italic")
        box = Static(card, classes="end")
        box.styles.border = ("double", col)
        await self.query_one("#log").mount(box)
        self.busy = False

    # ---- dice -------------------------------------------------------------------------------
    async def roll(self, mod, dc):
        if TINHORN:
            n = self.tinhorn(mod, dc)
            if n:
                return n
        n = random.randint(1, 20)
        if not self.gfx:
            await asyncio.sleep(0.4)
            return n
        t = tier(n, n + mod, dc)
        col = COLOR[t]
        self.rolling = True
        frames = await asyncio.to_thread(d20_frames, n, col, mod, dc, BADGE[t], self.noir, self.stage_width())
        for i, fr in enumerate(frames):
            landed = i >= len(frames) - 3
            bcol = "#b8b8b8" if self.noir else (col if landed else WAVE[i % len(WAVE)])
            self.stage.styles.border = ("double" if (landed and t in ("crit", "fumble")) else "round", bcol)
            self.stage.update(fr)
            await asyncio.sleep(0.038 + 0.005 * i ** 1.45 if not landed else 0.22)
        if n == 20:
            self.bell()
        sting = {"crit": ("crit_chime", 0.18), "fumble": ("botch_thud", 0.20),
                 "miss": ("miss_drop", 0.15), "ok": ("ok_ping", 0.14)}.get(t)
        if sting:
            self.play(*sting)
        self.run_worker(self.fx(t))
        await asyncio.sleep(1.35)
        return n

    def tinhorn(self, mod, dc):
        """Seeded one-shot roll gives the real number; then replay the same seed in the arena."""
        seed = str(random.randrange(2 ** 32))
        expr = ["d20" + ("%+d" % mod if mod else ""), "vs", str(dc)]
        try:
            out = subprocess.run([TINHORN, "--json", "--seed", seed] + expr,
                                 capture_output=True, text=True, timeout=10)
            n = int(json.loads(out.stdout)["total"]) - mod
            if not 1 <= n <= 20:
                return None
            with self.suspend():
                subprocess.run([TINHORN, "--seed", seed] + expr)
            return n
        except SuspendNotSupported:
            return None
        except Exception as e:
            self.notify("tinhorn failed (%s); using the built-in d20" % e, severity="warning")
            return None

    # ---- actions ----------------------------------------------------------------------------
    def action_halt(self):
        x, o = self.query_one("#in"), self.query_one("#ol")
        if o.has_focus and x.display and not self.busy:
            x.focus()
        else:
            self.halt.set()
        if not self.safe:
            self.play("key5", vol=0.18)
            self.run_worker(self.fx("esc"))
            self.notify(random.choice(ESC_THREATS), title="📸 oops, sorry", severity="warning", timeout=7)

    def action_new(self):
        if self.busy:
            return self.notify("wait for the story to finish, or press esc to stop it", severity="warning")
        self.busy = True
        self.run_worker(self.deal())

    def action_gfx(self):
        self.gfx = not self.gfx
        self.stage.display = self.gfx and not self.safe

    def action_audio(self):
        self.audio = not self.audio
        self.notify("audio: " + ("on" if self.audio else "muted"))

    async def action_quit(self):
        now = time.monotonic()
        if not self.safe and now - getattr(self, "_c_armed", 0.0) > 6.0:
            self._c_armed = now
            self.play("miss_drop", vol=0.14)
            self.notify(random.choice(CTRL_C_TRON), title="MCP // GRID EXIT", severity="warning", timeout=6)
            return
        self.halt.set()
        await super().action_quit()

    def action_mock_quit(self):
        n = getattr(self, "_q_tries", 0)
        self._q_tries = n + 1
        msg = CTRL_Q_TAUNTS[n] if n < len(CTRL_Q_TAUNTS) else f"attempt #{n + 1} with ^q. still trapped. maybe try ^c."
        self.notify(msg, title="nope", severity="warning", timeout=7)

    async def action_shot(self):
        svg = self.export_screenshot(title="mmmhmmm")
        title, msg = await asyncio.to_thread(copy_screenshot, svg)
        self.notify(msg, title=title, timeout=7)

    def action_save(self):
        d = os.path.expanduser("~/selftalk")
        os.makedirs(d, mode=0o700, exist_ok=True)
        f = os.path.join(d, time.strftime("%Y%m%d-%H%M%S") + ".md")
        with os.fdopen(os.open(f, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as w:
            w.write("\n\n".join(x["role"] + ": " + x["content"] for x in self.hist[1:]))
        self.notify(f, title="saved")


class Gallery(App):
    """Model-free art gallery: `mmmhmmm --art`. Space = next scene, q = quit."""
    CSS = "#s { height: 12; margin: 1 2; border: round $primary; content-align: center middle; background: #06060c; } #i { margin: 0 2; }"
    BINDINGS = [Binding("ctrl+c", "quit", "quit", priority=True),
                Binding("ctrl+q", "mock_quit", show=False, priority=True),
                Binding("ctrl+p", "shot", "screenshot", priority=True),
                ("space", "next", "next"), ("q", "quit", "quit")]
    NAMES = ["idle", "crit", "ok", "miss", "fumble", "glory", "doom", "clippy", "d20"]

    def compose(self):
        yield Static("", id="s")
        yield Static("", id="i")
        yield Footer()

    def on_mount(self):
        self.theme = "tokyo-night"
        self.k, self.frames, self.fi = -1, [], 0
        self.set_interval(1 / 8, self.tick)
        self.run_worker(self.action_next())

    def action_mock_quit(self):
        n = getattr(self, "_q_tries", 0)
        self._q_tries = n + 1
        msg = CTRL_Q_TAUNTS[n] if n < len(CTRL_Q_TAUNTS) else f"attempt #{n + 1} with ^q. still trapped. maybe try ^c."
        self.notify(msg, title="nope", severity="warning", timeout=7)

    async def action_quit(self):
        now = time.monotonic()
        if now - getattr(self, "_c_armed", 0.0) > 6.0:
            self._c_armed = now
            self.notify(random.choice(CTRL_C_TRON), title="MCP // GRID EXIT", severity="warning", timeout=6)
            return
        await super().action_quit()

    async def action_shot(self):
        svg = self.export_screenshot(title="mmmhmmm")
        title, msg = await asyncio.to_thread(copy_screenshot, svg)
        self.notify(msg, title=title, timeout=7)

    def stage_width(self):
        try:
            cw = self.query_one("#s").content_size.width
        except Exception:
            cw = 0
        return max(32, cw or (self.size.width - 6))

    def on_resize(self):
        if getattr(self, "k", -1) >= 0:
            self.run_worker(self.render_current())

    def tick(self):
        if self.frames:
            self.fi = (self.fi + 1) % len(self.frames)
            self.query_one("#s").update(self.frames[self.fi])

    async def render_current(self):
        name = self.NAMES[self.k]
        w = self.stage_width()
        if name == "d20":
            n = random.randint(1, 20)
            self.frames = await asyncio.to_thread(
                d20_frames, n, "#ffd166", 2, 12, "NATURAL 20" if n == 20 else "ROLL", False, w)
        else:
            self.frames = await asyncio.to_thread(frames_for, name, w=w)
        self.fi = 0
        self.query_one("#i").update("%s   |   scene: %s (%d frames, %dx%d)   |   art dir: %s" % (
            renderer_name(), name, len(self.frames), w, SH, ART))

    async def action_next(self):
        self.k = (self.k + 1) % len(self.NAMES)
        await self.render_current()


def main():
    app = (Gallery if "--art" in sys.argv else Game)()
    app.run()
    if getattr(app, "_reexec", False):
        uvx = shutil.which("uvx")
        if uvx:
            os.execvp(uvx, [uvx, "--refresh", "--from", f"git+https://github.com/{REPO}", "mmmhmmm", *sys.argv[1:]])


if __name__ == "__main__":
    main()
