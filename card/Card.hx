import flash.display.CapsStyle;
import flash.display.GradientType;
import flash.display.Graphics;
import flash.display.JointStyle;
import flash.display.LineScaleMode;
import flash.display.Shape;
import flash.display.Sprite;
import flash.display.StageAlign;
import flash.display.StageScaleMode;
import flash.events.Event;
import flash.external.ExternalInterface;
import flash.filters.BitmapFilter;
import flash.filters.DropShadowFilter;
import flash.filters.GlowFilter;
import flash.geom.Matrix;
import flash.text.Font;
import flash.text.TextField;
import flash.text.TextFieldAutoSize;
import flash.text.TextFormat;

// Inter SemiBold (SIL OFL 1.1), exactly the characters of _FONT_RANGES in src/report.py:
// Latin-1, Latin Extended-A (without U+0149, which Inter lacks), Cyrillic, dashes, quotes, … and €.
@:font("Inter-SemiBold.ttf", "\u0020-\u007e\u00a0-\u0148\u014a-\u017f\u0400-\u045f\u2013-\u2014\u2018-\u2019\u201c-\u201d\u2026\u20ac") class InterFont extends Font {}

/**
	The card of Marks of Excellence Calculator after design B: garage 400 x 400 and battle 300 x 139
	pixels at interface scale 1. The mod reaches it as movie.root.card (Root.hx), passes JSON from
	src/report.py to setData and the card's screen pixel to moveTo: the film covers the whole screen,
	like the client's own films. The film takes no mouse itself. The mod passes a click on the garage
	card to click(), so the client does not also click what lies behind the card. The film answers
	through ExternalInterface: "moe.open", "moe.settings", "moe.set" and "moe.error".
**/
@:keep class Card extends Sprite {
	// Ink, muted, faint, gold, green and red of the two themes: modern is design B, classic
	// follows the client's own interface (cream text on a flat, square, dark panel).
	static var THEMES = [
		[0xf0f6fc, 0xa6b3c1, 0x75828f, 0xfaca4b, 0x54dd7d, 0xff645f],
		[0xe9e2bf, 0xa6a28f, 0x7d7b6d, 0xffc363, 0x8cd43c, 0xe8412c]
	];
	// The theme of the mod's last data; draw() sets it and its colours.
	var classic = false;
	var INK:Int;
	var MUTED:Int;
	var FAINT:Int;
	var GOLD:Int;
	var GREEN:Int;
	var RED:Int;
	static inline var WHITE = 0xffffff;
	// CSS letter-spacing: .09em for 11 px labels, -.02em for the 30 px value.
	static inline var LABEL = .99;
	static inline var BIG = -.6;
	// Growth of the pulse around the live dot and its period in milliseconds.
	static inline var PULSE = 7.0;
	static inline var PERIOD = 1800;
	// Height of the folded garage card and of the one that shows its settings (_FOLDED and
	// _SETTINGS in src/runtime.py), and the time to slide from one height to another in ms. The
	// help's height comes from the mod (d.infoHigh): it follows the lines of the mod's folder.
	static inline var FOLDED = 206;
	static inline var SETTINGS = 272;
	static inline var SLIDE = 260;

	var content = new Sprite();
	var font:String;
	// Theme "classic": the client's own fonts from its font library (gfxfontlib.swf, imported by
	// swf.py), bold for large values and regular for the rest. Where these names draw no glyphs,
	// the card keeps Inter. Ruffle has no such library and draws its own font for them.
	// client() asks once per film.
	var clientFonts = false;
	static var fontlib:Null<Bool> = null;
	var ring:Shape;
	// Where the drawing helpers put their parts: content, or the masked parts of the garage card.
	var layer:Sprite;
	// Garage card: surface, mask of its parts and the arrow, redrawn while it slides.
	var back:Shape;
	var clip:Shape;
	var arrow:Shape;
	// The mod's last data. A setting chosen in here changes it and goes to the mod ("moe.set").
	var data:Dynamic;
	var open = false;
	// Garage card: what stands below its head. The settings and the help stand in place of its
	// values, in a card SETTINGS or d.infoHigh high.
	static inline var VALUES = 0;
	static inline var OPTIONS = 1;
	static inline var HELP = 2;
	var page = VALUES;
	// The settings ask whether to reset.
	var asking = false;
	// The slide between two heights, as shares of the way from folded (0) to open (1), and
	// its start.
	var sliding = false;
	var from:Float = 0;
	var to:Float = 0;
	var since:Float = -SLIDE;

	public function new() {
		super();
		Font.registerFont(InterFont);
		font = new InterFont().fontName;
		addChild(content);
		layer = content;
		addEventListener(Event.ENTER_FRAME, frame);
	}

	/** Takes the mod's data and draws the card anew; errors go to the mod as "moe.error". **/
	public function setData(json:String):Void {
		try {
			src = json;
			at = 0;
			var d:Dynamic = next();
			if (stage != null) {
				stage.scaleMode = StageScaleMode.NO_SCALE;
				stage.align = StageAlign.TOP_LEFT;
			}
			// A new film gets the state the mod kept, without sliding. aim() reads the help's
			// height from these data.
			data = d;
			if (d.card == "garage" && d.open != open) {
				open = d.open;
				aim(true);
			}
		} catch (e:flash.errors.Error) {
			fail("data", e);
			return;
		}
		draw();
	}

	/** Draws the card from the mod's data and the state in here. **/
	function draw() {
		var d = data;
		var step:String = d.card;
		try {
			while (content.numChildren > 0)
				content.removeChildAt(0);
			layer = content;
			ring = null;
			back = null;
			var scale:Float = d.scale, clear:Float = d.transparency;
			classic = d.theme == "classic";
			clientFonts = classic && client();
			var colours = THEMES[classic ? 1 : 0];
			INK = colours[0];
			MUTED = colours[1];
			FAINT = colours[2];
			GOLD = colours[3];
			GREEN = colours[4];
			RED = colours[5];
			content.scaleX = content.scaleY = scale;
			content.alpha = 1 - clear / 100;
			if (d.card == "garage") {
				back = new Shape();
				back.filters = shadows();
				content.addChild(back);
				layer = new Sprite();
				content.addChild(layer);
				garage(d);
				clip = new Shape();
				content.addChild(clip);
				layer.mask = clip;
				arrow = new Shape();
				arrow.x = 200;
				// A card that is always open has nothing to fold, nor has one that shows its
				// settings or its help.
				arrow.visible = !d.garageAlwaysOpen && page == VALUES;
				arrow.graphics.lineStyle(1.5, INK, 1, false, LineScaleMode.NORMAL, CapsStyle.ROUND, JointStyle.ROUND);
				arrow.graphics.moveTo(-5, -2.5);
				arrow.graphics.lineTo(0, 2.5);
				arrow.graphics.lineTo(5, -2.5);
				content.addChild(arrow);
				fold();
			} else
				battle(d);
		} catch (e:flash.errors.Error) {
			// Half a garage card does not fold: clicks and frames leave it alone.
			back = null;
			fail(step, e);
		}
	}

	/** Tells the mod where the film stopped: the step and the parts drawn so far. **/
	function fail(step:String, e:flash.errors.Error) {
		// Typed catches: Haxe wraps a Dynamic catch in haxe.Exception, which fails in players
		// without stack traces (Ruffle).
		try {
			ExternalInterface.call("moe.error", step + ", part " + layer.numChildren + ": " + e);
		} catch (_:flash.errors.Error) {}
	}

	/**
		Puts the card's top left corner at a screen pixel. The client draws a film from the top left
		corner of the screen wherever its component is, so the place is set in here, as the client
		does it for its crosshair (as_recreateDevice) and damage indicator (as_setPosition).
	**/
	public function moveTo(x:Float, y:Float):Void {
		content.x = x;
		content.y = y;
	}

	/**
		The card's height as a share of the way from folded (0) to open (1): SLIDE ms from one
		height to another, eased like CSS ease-out.
	**/
	function share():Float {
		var t = Math.min((flash.Lib.getTimer() - since) / SLIDE, 1);
		return from + (to - from) * (1 - Math.pow(1 - t, 3));
	}

	/**
		Heads for the height of the card's state from where the card is now: SETTINGS high with
		the settings, as high as the mod says with the help, else open or folded. A new film is
		there at once.
	**/
	function aim(jump:Bool = false) {
		var d = data;
		var info:Float = d.infoHigh;
		var high = page == HELP ? info : SETTINGS;
		var goal = page != VALUES ? (high - FOLDED) / (400 - FOLDED) : open ? 1.0 : 0.0;
		from = jump ? goal : share();
		to = goal;
		since = flash.Lib.getTimer();
		sliding = !jump;
	}

	/** The garage card at its current height: surface, visible parts and the arrow. **/
	function fold() {
		var s = share();
		var height = FOLDED + (400 - FOLDED) * s;
		back.graphics.clear();
		background(back.graphics, 400, height, GOLD, false);
		// The handle that folds the card: a button under the arrow, 10 px clear of the edge
		// below and of the parts above.
		if (arrow.visible)
			button(back.graphics, 176, height - 23, 48, 13);
		// The parts end above the handle, without one at the card's margin.
		clip.graphics.clear();
		clip.graphics.beginFill(0);
		clip.graphics.drawRect(0, 0, 400, height - (arrow.visible ? 24 : 19));
		clip.graphics.endFill();
		arrow.y = height - 16.5;
		arrow.rotation = 180 * s;
	}

	/**
		A click on the garage card at a card pixel, from the mod (Panel.mouse): on the wheel it
		shows or hides the settings, on the info button the help, on a setting it chooses it.
		While the card shows its values a click elsewhere folds or unfolds it, also during a
		slide. The places are those of the two buttons in garage(), with 4 px around them and
		the gap between them shared, and of options().
	**/
	public function click(x:Float, y:Float):Void {
		if (back == null)
			return;
		var d = data;
		// A question about the reset holds for this one click.
		var asked = asking;
		asking = false;
		if (x >= 325 && y >= 15 && y < 46) {
			// A button shows its page, a second click the values again.
			var wanted = x >= 355 ? OPTIONS : HELP;
			page = page == wanted ? VALUES : wanted;
			aim();
			draw();
			// The mod takes clicks on the card as high as it stands: a page, and whether it is
			// the higher help.
			try {
				ExternalInterface.call("moe.settings", page != VALUES, page == HELP);
			} catch (_:flash.errors.Error) {}
		} else if (page == OPTIONS && x >= 33 && x < 367) {
			if (y >= 95 && y < 118) {
				var steps:Array<Dynamic> = d.steps;
				choose("transparency", 10 * Std.int((x - 33) * steps.length / 338));
			} else if (y >= 129 && y < 157) {
				// First the fold state, which the card takes when its settings close.
				slide(x < 200);
				choose("garageAlwaysOpen", x < 200);
			} else if (y >= 167 && y < 195)
				choose("theme", x < 200 ? "modern" : "classic");
			else if (y >= 211 && y < 239 && asked) {
				// Yes: the mod knows the defaults, it answers with them and puts the card back.
				if (x >= 237 && x < 301) {
					try {
						ExternalInterface.call("moe.set", "reset", true);
					} catch (_:flash.errors.Error) {}
				}
			} else if (y >= 211 && y < 239 && x >= 100 && x < 300)
				asking = true;
		} else if (page == VALUES && !d.garageAlwaysOpen)
			slide(!open);
		if (asked || asking)
			draw();
	}

	/** A setting chosen in here: the card shows it at once and the mod keeps it ("moe.set"). **/
	function choose(name:String, value:Dynamic) {
		if (untyped data[name] == value)
			return;
		untyped data[name] = value;
		draw();
		try {
			ExternalInterface.call("moe.set", name, value);
		} catch (_:flash.errors.Error) {}
	}

	/**
		Folds or unfolds the garage card and tells the mod. The card slides there from where it
		is now; one that shows its settings takes the state when they close.
	**/
	function slide(state:Bool) {
		if (state == open)
			return;
		open = state;
		aim();
		try {
			ExternalInterface.call("moe.open", open);
		} catch (_:flash.errors.Error) {}
	}

	function frame(_:Event) {
		if (sliding && back != null) {
			// Checked first, so the last frame draws the end state.
			sliding = flash.Lib.getTimer() - since < SLIDE;
			fold();
		}
		pulse();
	}

	/**
		Reads the mod's JSON with core AS3 only: Scaleform has no JSON class (Error #1065) and
		Haxe's reader failed there (Error #1014), see AGENTS.md. shortcut: compact JSON in ASCII
		with \u escapes, as runtime.py writes it; other JSON needs a full reader.
	**/
	var src:String;
	var at:Int;

	function next():Dynamic {
		var c = src.charAt(at);
		if (c == "{" || c == "[") {
			var list = c == "[", end = c == "[" ? "]" : "}";
			var value:Dynamic = list ? [] : {};
			at++;
			while (at < src.length && src.charAt(at) != end) {
				if (list)
					value.push(next());
				else {
					var key:String = next();
					at++; // ':'
					untyped value[key] = next();
				}
				// A value ends with "," or the closing bracket. Anything else stops the loop, so a
				// broken text cannot hang the client.
				if (src.charAt(at) != ",")
					break;
				at++;
			}
			at++;
			return value;
		}
		if (c == '"') {
			var text = "";
			at++;
			while (at < src.length && (c = src.charAt(at++)) != '"') {
				if (c == "\\") {
					c = src.charAt(at++);
					if (c == "u") {
						c = untyped __global__["String"].fromCharCode(__global__["parseInt"](src.substr(at, 4), 16));
						at += 4;
					} else
						c = c == "n" ? "\n" : c == "r" ? "\r" : c == "t" ? "\t" : c == "b" ? "\x08" : c == "f" ? "\x0c" : c;
				}
				text += c;
			}
			return text;
		}
		var start = at;
		while (at < src.length && ",]}".indexOf(src.charAt(at)) < 0)
			at++;
		var word = src.substring(start, at);
		return word == "true" ? true : word == "false" ? false : word == "null" ? null : untyped __global__["parseFloat"](word);
	}

	function garage(d:Dynamic) {
		// Tier, info button and wheel sit on the name's line.
		button(shape(), 358, 19, 23, 23, page == OPTIONS);
		gear(369.5, 30.5, page == OPTIONS ? GOLD : INK);
		button(shape(), 329, 19, 23, 23, page == HELP);
		text("i", 15, page == HELP ? GOLD : INK, 340.5, 36, .5);
		var left = pill(d.tier, 321, 19, 23, 10, 34, MUTED, WHITE, .06, .12);
		text(d.title, 20, INK, 19, 38, 0, 0, left - 12 - 19);
		var marks:Int = d.marks;
		for (i in 0...3) {
			var on = i < marks;
			var g = shape(on ? [new GlowFilter(GOLD, .7, 10, 10, 1, 2)] : null);
			g.beginFill(on ? GOLD : WHITE, on ? 1 : .14);
			var e = classic ? 0 : 6;
			g.drawRoundRect(19 + 27 * i, 54, 22, 6, e, e);
			g.endFill();
		}
		label(d.marksLabel, 106, 61);

		if (page != VALUES) {
			// The settings and the help stand alone: the card ends below them.
			if (page == OPTIONS)
				options(d);
			else
				help(d);
			return;
		}
		progress(d);

		box(19, 189, 362, 93, 12, WHITE, .045, .07);
		label(d.next, 33, 215.5);
		pill(d.pill, 367, 201, 21, 9, 215, GOLD, GOLD, .16, 0);
		var stats:Array<Dynamic> = d.stats;
		var columns = [33, 157.33, 268.66];
		for (i in 0...3) {
			if (i > 0)
				box(columns[i] - 12, 232, 1, 38, 0, WHITE, .08);
			label(stats[i][0], columns[i], 243);
			text(stats[i][1], 16, i == 2 ? GOLD : INK, columns[i], 266);
		}

		label(d.thLabel, 19, 304);
		var tiles:Array<Dynamic> = d.th;
		for (i in 0...4) {
			var x = 19 + 92 * i;
			var done:Bool = tiles[i][2];
			box(x, 316, 86, 51, 10, done ? GREEN : WHITE, done ? .14 : .045, done ? .35 : .06, done ? GREEN : WHITE);
			if (done)
				check(x + 73, 329);
			label(tiles[i][0], x + 10, 335, done ? GREEN : MUTED);
			text(tiles[i][1], 14, done ? GREEN : INK, x + 10, 355);
		}
	}

	/** The rating and its bar: the upper half below the head. **/
	function progress(d:Dynamic) {
		label(d.progress, 19, 88);
		var end = text(d.big, 30, GOLD, 19, 122, 0, BIG);
		text(d.unit, 16.5, MUTED, end + 3, 122);
		label(d.avgLabel, 381, 88, MUTED, 1);
		text(d.avg, 16, INK, 381, 128, 1);
		box(19, 146, 362, 8, 4, WHITE, .1);
		var fill:Float = d.fill;
		if (fill > 0) {
			var g = shape([new GlowFilter(GOLD, .55, 12, 12, 1, 2)]);
			var m = new Matrix();
			m.createGradientBox(362 * fill, 8, 0, 19, 146);
			g.beginGradientFill(GradientType.LINEAR, [0xd18e35, GOLD], [1, 1], [0, 255], m);
			capsule(g, 19, 146, 362 * fill, 8, true, true);
			g.endFill();
		}
		var ticks:Array<Dynamic> = d.ticks;
		for (tick in ticks) {
			var x = 19 + 362 * tick[0] / 100;
			var hit:Bool = tick[2];
			box(x - 1, 142, 2, 16, 1, hit ? 0x0b121a : WHITE, hit ? .75 : .55);
			label(tick[1], x, 173, FAINT, .5);
		}
	}

	/**
		The settings in place of the card's values, in a card SETTINGS high: the transparency in
		steps of ten, whether the card is always open or folded, the theme, and the button that
		resets all that was set in the game.
	**/
	function options(d:Dynamic) {
		box(19, 73, 362, 180, 12, WHITE, .045, .07);
		var steps:Array<Dynamic> = d.steps, clear:Float = d.transparency, always:Bool = d.garageAlwaysOpen;
		var step = Std.int(Math.min(Math.round(clear / 10), steps.length - 1));
		label(d.clearLabel, 33, 95);
		label(steps[step], 367, 95, INK, 1);
		var pitch = 338 / steps.length;
		for (i in 0...steps.length)
			box(33 + pitch * i, 103, pitch - 4, 10, 5, i <= step ? GOLD : WHITE, i <= step ? 1 : .1);
		var rows:Array<Array<Dynamic>> = [d.modes, d.themes];
		for (row in 0...2)
			for (i in 0...2) {
				var on = row == 0 ? (i == 0) == always : (i == 1) == classic;
				button(shape(), 33 + 170 * i, 129 + 38 * row, 164, 28, on);
				label(rows[row][i], 115 + 170 * i, 147 + 38 * row, on ? GOLD : INK, .5);
			}
		if (asking) {
			text(d.resetAsk, 11, GOLD, 33, 229, 0, LABEL, 194);
			button(shape(), 239, 211, 60, 28);
			button(shape(), 307, 211, 60, 28);
			label(d.yes, 269, 229, RED, .5);
			label(d.no, 337, 229, INK, .5);
		} else {
			button(shape(), 100, 211, 200, 28);
			label(d.reset, 200, 229, INK, .5);
		}
	}

	/**
		The help in place of the card's values, in a card as high as the mod says (d.infoHigh):
		how to move the cards, how to put them back, where the settings lie for a backup and the
		source of the thresholds with the notice its terms require. The mod's text comes in
		blocks, each a heading and its lines.
	**/
	function help(d:Dynamic) {
		var info:Float = d.infoHigh;
		box(19, 73, 362, info - 73 - 19, 12, WHITE, .045, .07);
		var blocks:Array<Dynamic> = d.help;
		var y = 100.0;
		for (block in blocks) {
			var lines:Array<Dynamic> = block;
			label(lines[0], 33, y, GOLD);
			for (i in 1...lines.length)
				text(lines[i], 12.5, INK, 33, y + 4 + 18 * i, 0, 0, 334);
			y += 18 * lines.length + 16;
		}
	}

	/** The wheel for the settings: a ring with eight teeth around (x, y). **/
	function gear(x:Float, y:Float, colour:Int) {
		var g = shape();
		g.lineStyle(2.2, colour);
		g.drawCircle(x, y, 4);
		g.lineStyle(2.6, colour, 1, false, LineScaleMode.NORMAL, CapsStyle.NONE);
		for (i in 0...8) {
			var c = Math.cos(Math.PI / 4 * i), s = Math.sin(Math.PI / 4 * i);
			g.moveTo(x + 4.8 * c, y + 4.8 * s);
			g.lineTo(x + 7.2 * c, y + 7.2 * s);
		}
	}

	function battle(d:Dynamic) {
		var accent = d.accent == "green" ? GREEN : d.accent == "red" ? RED : GOLD;
		background(shape(shadows()), 300, 139, accent, true);
		ring = new Shape();
		ring.graphics.beginFill(accent);
		ring.graphics.drawCircle(0, 0, 1);
		ring.graphics.endFill();
		ring.x = 20.5;
		ring.y = 24;
		content.addChild(ring);
		pulse();
		var g = shape();
		g.beginFill(accent);
		g.drawCircle(20.5, 24, 3.5);
		g.endFill();
		var end = label(d.live, 32, 29);
		text(d.name, 14, MUTED, 283, 29, 1, 0, 283 - end - 12);

		var x = 17.0;
		if (d.tilde)
			x = text("~", 21, MUTED, x, 72 - 2.52) + 1;
		x = text(d.big, 30, INK, x, 72, 0, BIG);
		text(d.unit, 16.5, MUTED, x + 3, 72);
		if (d.change != null) {
			var arrow:Int = d.arrow;
			var tf = field(d.change, 14, accent);
			var left = 283 - (10 + (arrow != 0 ? 14 : 0) + tf.textWidth + 10);
			box(left, 50.5, 283 - left, 26, 13, accent, .16, .38, accent);
			if (arrow != 0) {
				var g = shape();
				g.beginFill(accent);
				var tip = arrow > 0 ? 60 : 67, base = arrow > 0 ? 67 : 60;
				g.moveTo(left + 14, tip);
				g.lineTo(left + 18, base);
				g.lineTo(left + 10, base);
				g.endFill();
			}
			place(tf, left + 10 + (arrow != 0 ? 14 : 0), 68.5);
		}

		box(17, 94, 266, 8, 4, WHITE, .1);
		if (d.bar != null) {
			var first:Float = d.bar[0], second:Float = d.bar[1];
			if (first > 0) {
				var g = shape();
				g.beginFill(classic ? MUTED : 0xc7d2de, .55);
				capsule(g, 17, 94, 266 * first, 8, true, false);
				g.endFill();
			}
			if (second > first) {
				var g = shape([new GlowFilter(accent, .65, 12, 12, 1, 2)]);
				g.beginFill(accent);
				// Without a grey part the change starts round at the bar's start.
				capsule(g, 17 + 266 * first, 94, 266 * (second - first), 8, first <= 0, true);
				g.endFill();
			}
		}
		label(d.left, 17, 121, FAINT);
		label(d.right, 283, 121, FAINT, 1);
	}

	/** The card's shadow, like box-shadow of .card in the design. **/
	static function shadows():Array<BitmapFilter> {
		return [
			new DropShadowFilter(16, 90, 0, .5, 30, 30, 1, 2),
			new DropShadowFilter(2, 90, 0, .25, 8, 8, 1, 2)
		];
	}

	/** Surface with border and accent glow, like .card in the design; g carries the shadow. **/
	function background(g:Graphics, width:Float, height:Float, accent:Int, glowRight:Bool) {
		var m = new Matrix();
		if (classic) {
			// Like the client's panels: a hairline rim, a flat dark ground and the accent on top.
			g.beginFill(0x4d4b41);
			g.drawRect(0, 0, width, height);
			g.endFill();
			m.createGradientBox(width - 2, height - 2, Math.PI / 2, 1, 1);
			g.beginGradientFill(GradientType.LINEAR, [0x2a2923, 0x151411], [1, 1], [0, 255], m);
			g.drawRect(1, 1, width - 2, height - 2);
			g.endFill();
			g.beginFill(accent);
			g.drawRect(1, 1, width - 2, 2);
			g.endFill();
			return;
		}
		// Border: a gradient at 150deg under the whole card, as CSS paints its border box.
		m.createGradientBox(width, height, Math.PI / 3, 0, 0);
		g.beginGradientFill(GradientType.LINEAR, [accent, WHITE, WHITE, WHITE], [.75, .07, .04, .14], [0, 97, 179, 255], m);
		g.drawRoundRect(0, 0, width, height, 32, 32);
		g.endFill();
		m.createGradientBox(width - 2, height - 2, Math.PI / 2, 1, 1);
		// Opaque: how much shows through is the user's setting (transparency in draw()).
		g.beginGradientFill(GradientType.LINEAR, [0x141b24, 0x080e16], [1, 1], [0, 255], m);
		g.drawRoundRect(1, 1, width - 2, height - 2, 30, 30);
		g.endFill();
		// radial-gradient(90% 60% at the top left or right corner, accent 24% to transparent 70%)
		var rx = .9 * (width - 2), ry = .6 * (height - 2), cx = glowRight ? width - 1 : 1;
		m.createGradientBox(2 * rx, 2 * ry, 0, cx - rx, 1 - ry);
		g.beginGradientFill(GradientType.RADIAL, [accent, accent], [.24, 0], [0, 178], m);
		g.drawRoundRect(1, 1, width - 2, height - 2, 30, 30);
		g.endFill();
	}

	function shape(?filters:Array<BitmapFilter>):Graphics {
		var s = new Shape();
		if (filters != null)
			s.filters = filters;
		layer.addChild(s);
		return s.graphics;
	}

	/** Rounded box, optionally with an inset 1 px line (CSS box-shadow: inset 0 0 0 1px). **/
	function box(x:Float, y:Float, w:Float, h:Float, radius:Float, colour:Int, alpha:Float, lineAlpha:Float = 0, line:Int = WHITE) {
		var g = shape();
		// The classic theme has square corners.
		var e = classic ? 0 : 2 * radius;
		g.beginFill(colour, alpha);
		g.drawRoundRect(x, y, w, h, e, e);
		g.endFill();
		if (lineAlpha > 0) {
			g.lineStyle(1, line, lineAlpha);
			g.drawRoundRect(x + .5, y + .5, w - 1, h - 1, Math.max(e - 1, 0), Math.max(e - 1, 0));
		}
	}

	/** A pill for what takes a click: lighter at the top with a clear rim, gold while it is on. **/
	function button(g:Graphics, x:Float, y:Float, w:Float, h:Float, on:Bool = false) {
		var colour = on ? GOLD : WHITE, e = classic ? 0 : h;
		var m = new Matrix();
		m.createGradientBox(w, h, Math.PI / 2, x, y);
		g.beginGradientFill(GradientType.LINEAR, [colour, colour], on ? [.34, .14] : [.2, .07], [0, 255], m);
		g.drawRoundRect(x, y, w, h, e, e);
		g.endFill();
		g.lineStyle(1, colour, on ? .6 : .32);
		g.drawRoundRect(x + .5, y + .5, w - 1, h - 1, Math.max(e - 1, 0), Math.max(e - 1, 0));
	}

	/** Bar with round ends on the chosen sides; a short bar gets flatter ends, as in CSS. **/
	function capsule(g:Graphics, x:Float, y:Float, w:Float, h:Float, left:Bool, right:Bool) {
		if (classic)
			left = right = false;
		var ends = (left ? 1 : 0) + (right ? 1 : 0);
		var r = ends > 0 ? Math.min(h / 2, w / ends) : 0, a = left ? r : 0, b = right ? r : 0;
		g.moveTo(x + a, y);
		g.lineTo(x + w - b, y);
		if (right) {
			g.curveTo(x + w, y, x + w, y + h / 2);
			g.curveTo(x + w, y + h, x + w - b, y + h);
		} else {
			g.lineTo(x + w, y + h);
		}
		g.lineTo(x + a, y + h);
		if (left) {
			g.curveTo(x, y + h, x, y + h / 2);
			g.curveTo(x, y, x + a, y);
		} else {
			g.lineTo(x, y);
		}
	}

	/** The hook of a reached threshold: right and bottom border of a 4 x 8 box, turned by 45deg. **/
	function check(x:Float, y:Float) {
		var g = shape();
		g.lineStyle(2, GREEN, 1, false, LineScaleMode.NORMAL, CapsStyle.SQUARE, JointStyle.MITER);
		g.moveTo(x - 2.83, y + 1.41);
		g.lineTo(x - 1.41, y + 2.83);
		g.lineTo(x + 2.83, y - 1.41);
	}

	/** Pill right-aligned at right, as wide as its label; returns its left edge. **/
	function pill(value:String, right:Float, y:Float, height:Float, pad:Float, baseline:Float, colour:Int, fill:Int, alpha:Float, lineAlpha:Float):Float {
		var tf = field(value, 11, colour, LABEL);
		var left = right - pad - tf.textWidth - pad;
		box(left, y, right - left, height, height / 2, fill, alpha, lineAlpha);
		place(tf, left + pad, baseline);
		return left;
	}

	/** Whether the client's font library draws glyphs here (Scaleform with gfxfontlib.swf). **/
	static function client():Bool {
		if (fontlib == null) {
			var tf = new TextField();
			tf.embedFonts = true;
			tf.autoSize = TextFieldAutoSize.LEFT;
			tf.defaultTextFormat = new TextFormat("$FieldFont", 12);
			tf.text = "0";
			fontlib = tf.textWidth > 0;
		}
		return fontlib;
	}

	function field(value:String, size:Float, colour:Int, spacing:Float = 0):TextField {
		var name = !clientFonts ? font : size >= 18 ? "$TitleFont" : "$FieldFont";
		var format = new TextFormat(name, size, colour);
		format.letterSpacing = spacing;
		format.kerning = true;
		var tf = new TextField();
		tf.embedFonts = true;
		tf.selectable = false;
		tf.mouseEnabled = false;
		tf.autoSize = TextFieldAutoSize.LEFT;
		tf.defaultTextFormat = format;
		tf.text = value;
		return tf;
	}

	/** Puts the text's left edge (align 0), middle (.5) or right edge (1) at x and its baseline at y. **/
	function place(tf:TextField, x:Float, y:Float, align:Float = 0):Float {
		var width = tf.textWidth;
		// A text field keeps a gutter of 2 px around its text.
		tf.x = x - align * width - 2;
		tf.y = y - 2 - tf.getLineMetrics(0).ascent;
		layer.addChild(tf);
		return x - align * width + width;
	}

	/** Like place for a new text; one wider than max ends with "…". Returns its right edge. **/
	function text(value:String, size:Float, colour:Int, x:Float, y:Float, align:Float = 0, spacing:Float = 0, max:Float = -1):Float {
		if (value == null || value == "")
			return x;
		var tf = field(value, size, colour, spacing);
		var cut = value;
		while (max >= 0 && cut.length > 0 && tf.textWidth > max) {
			cut = cut.substr(0, cut.length - 1);
			tf.text = StringTools.rtrim(cut) + "…";
		}
		return place(tf, x, y, align);
	}

	function label(value:String, x:Float, y:Float, ?colour:Int, align:Float = 0):Float {
		return text(value, 11, colour == null ? MUTED : colour, x, y, align, LABEL);
	}

	/** The live dot's ring grows and fades every PERIOD ms (CSS: pulse 1.8s ease-out infinite). **/
	function pulse() {
		if (ring == null)
			return;
		var t = flash.Lib.getTimer() % PERIOD / PERIOD;
		var eased = 1 - Math.pow(1 - t, 3);
		ring.scaleX = ring.scaleY = 3.5 + PULSE * eased;
		ring.alpha = .7 * (1 - eased);
	}

	static function main() {
		var card = new Card();
		flash.Lib.current.addChild(card);
		(cast flash.Lib.current : flash.Boot).card = card;
	}
}
