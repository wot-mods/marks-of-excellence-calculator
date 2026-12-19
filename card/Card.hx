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

// Must equal _FONT_RANGES in src/report.py; U+0149 is left out because Inter lacks it.
@:font("Inter-SemiBold.ttf", " -~ -ňŊ-ſЀ-џ–-—‘-’“-”…€") class InterFont extends Font {}

/**
	src/runtime.py calls setData, moveTo and click as movie.root.card and handles the "moe.*" calls.
	No mouse events: a film taking input lets the client click behind the card too, so the mod passes clicks.
**/
@:keep class Card extends Sprite {
	static var THEMES = [
		[0xf0f6fc, 0xa6b3c1, 0x75828f, 0xfaca4b, 0x54dd7d, 0xff645f],
		[0xe9e2bf, 0xa6a28f, 0x7d7b6d, 0xffc363, 0x8cd43c, 0xe8412c]
	];
	static var GROUNDS = [[0x141b24, 0x080e16, 0x0e151d], [0x2a2923, 0x151411, 0x1f1e1a]];
	var classic = false;
	var INK:Int;
	var MUTED:Int;
	var FAINT:Int;
	var GOLD:Int;
	var GREEN:Int;
	var RED:Int;
	var TOP:Int;
	var BOTTOM:Int;
	var GROUND:Int;
	static inline var WHITE = 0xffffff;
	static inline var LABEL = .99;
	static inline var PULSE = 7.0;
	static inline var PERIOD = 1800;
	// Card sizes must equal _CARDS, _FOLDED, _LIST and _SETTINGS in src/runtime.py.
	static inline var WIDE = 320;
	static inline var FOLDED = 195;
	static inline var OPEN = 366;
	static inline var LIST = 326;
	static inline var SETTINGS = 306;
	static inline var SLIDE = 260;
	static inline var BATTLE_WIDE = 236;
	static inline var BATTLE_HIGH = 145;

	var content = new Sprite();
	var font:String;
	var clientFonts = false;
	static var fontlib:Null<Bool> = null;
	var ring:Shape;
	var layer:Sprite;
	var shades:Array<Shape>;
	var ground:Shape;
	var rim:Shape;
	var wide:Float = WIDE;
	var span:Float = OPEN;
	var accent:Int = 0;
	var glowRight = false;
	var through:Float = 0;
	var late = false;
	var handle:Shape;
	var clip:Shape;
	var arrow:Shape;
	var data:Dynamic;
	var open = false;
	static inline var VALUES = 0;
	static inline var OPTIONS = 1;
	static inline var HELP = 2;
	var page = VALUES;
	var asking = false;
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

	public function setData(json:String):Void {
		try {
			src = json;
			at = 0;
			var d:Dynamic = next();
			if (stage != null) {
				stage.scaleMode = StageScaleMode.NO_SCALE;
				stage.align = StageAlign.TOP_LEFT;
			}
			// aim() reads the new data. The mod's kept state and another view apply at once, without sliding.
			var view:Dynamic = data == null ? null : data.garageView;
			data = d;
			if (d.card == "garage" && (d.open != open || d.garageView != view)) {
				open = d.open;
				aim(true);
			}
		} catch (e:flash.errors.Error) {
			fail("data", e);
			return;
		}
		draw();
	}

	function draw() {
		var d = data;
		var step:String = d.card;
		try {
			while (content.numChildren > 0)
				content.removeChildAt(0);
			layer = content;
			ring = null;
			handle = null;
			var scale:Float = d.scale;
			through = d.transparency / 100;
			late = through >= .4;
			classic = d.theme == "classic";
			clientFonts = classic && client();
			var colours = THEMES[classic ? 1 : 0];
			var white = Math.min(through * 2, 1);
			INK = mix(colours[0], WHITE, white);
			MUTED = mix(colours[1], WHITE, white);
			FAINT = mix(colours[2], WHITE, white);
			GOLD = colours[3];
			GREEN = colours[4];
			RED = colours[5];
			var grounds = GROUNDS[classic ? 1 : 0];
			TOP = grounds[0];
			BOTTOM = grounds[1];
			GROUND = grounds[2];
			content.scaleX = content.scaleY = scale;
			var garageCard = d.card == "garage";
			wide = garageCard ? WIDE : BATTLE_WIDE;
			span = garageCard ? OPEN : BATTLE_HIGH;
			glowRight = !garageCard;
			accent = garageCard || d.accent == "gold" ? GOLD : d.accent == "green" ? GREEN : RED;
			shades = [shade(16, .5, 30), shade(2, .25, 8)];
			ground = new Shape();
			ground.alpha = 1 - through;
			content.addChild(ground);
			rim = new Shape();
			rim.alpha = through > .4 ? 1 - (through - .4) / 2 : 1;
			content.addChild(rim);
			if (garageCard) {
				handle = new Shape();
				content.addChild(handle);
				layer = new Sprite();
				content.addChild(layer);
				garage(d);
				clip = new Shape();
				content.addChild(clip);
				layer.mask = clip;
				arrow = new Shape();
				arrow.x = WIDE / 2;
				arrow.visible = !d.garageAlwaysOpen && page == VALUES;
				arrow.graphics.lineStyle(1.5, INK, 1, false, LineScaleMode.NORMAL, CapsStyle.ROUND, JointStyle.ROUND);
				arrow.graphics.moveTo(-5, -2.5);
				arrow.graphics.lineTo(0, 2.5);
				arrow.graphics.lineTo(5, -2.5);
				content.addChild(arrow);
				fold();
			} else {
				surface(BATTLE_HIGH);
				battle(d);
			}
		} catch (e:flash.errors.Error) {
			// Clicks and frames skip a half-drawn garage card.
			handle = null;
			fail(step, e);
		}
	}

	function fail(step:String, e:flash.errors.Error) {
		// Typed catches only: Haxe wraps a Dynamic catch in haxe.Exception,
		// which fails in players without stack traces (Ruffle).
		try {
			ExternalInterface.call("moe.error", step + ", part " + layer.numChildren + ": " + e);
		} catch (_:flash.errors.Error) {}
	}

	public function moveTo(x:Float, y:Float):Void {
		content.x = x;
		content.y = y;
	}

	function share():Float {
		var t = Math.min((flash.Lib.getTimer() - since) / SLIDE, 1);
		return from + (to - from) * (1 - Math.pow(1 - t, 3));
	}

	function full():Float {
		return data.garageView == "list" ? LIST : OPEN;
	}

	function aim(jump:Bool = false) {
		var d = data;
		var info:Float = d.infoHigh;
		var high = page == HELP ? info : SETTINGS;
		var goal = page != VALUES ? (high - FOLDED) / (full() - FOLDED) : open ? 1.0 : 0.0;
		from = jump ? goal : share();
		to = goal;
		since = flash.Lib.getTimer();
		sliding = !jump;
	}

	function fold() {
		var s = share();
		var height = FOLDED + (full() - FOLDED) * s;
		surface(height);
		var g = handle.graphics;
		g.clear();
		if (arrow.visible) {
			groundFill(g, 138, height - 23, 44, 13, classic ? 0 : 13);
			button(g, 138, height - 23, 44, 13);
		}
		// Folded, the parts end 11 px higher, above the box below the bar.
		clip.graphics.clear();
		clip.graphics.beginFill(0);
		clip.graphics.drawRect(0, 0, WIDE, height - (arrow.visible ? 24 + 11 * Math.max(1 - s, 0) : 19));
		clip.graphics.endFill();
		arrow.y = height - 16.5;
		arrow.rotation = 180 * s;
	}

	/** Areas in card pixels: the buttons of garage() plus 4 px (gap split) and the rows of options(). **/
	public function click(x:Float, y:Float):Void {
		if (handle == null)
			return;
		var d = data;
		var asked = asking;
		asking = false;
		if (x >= 250 && y >= 10 && y < 40) {
			var wanted = x >= 279 ? OPTIONS : HELP;
			page = page == wanted ? VALUES : wanted;
			aim();
			draw();
			// The mod hit-tests clicks against the height these two values give (Panel.viewed).
			try {
				ExternalInterface.call("moe.settings", page != VALUES, page == HELP);
			} catch (_:flash.errors.Error) {}
		} else if (page == OPTIONS && x >= 28 && x < 292) {
			if (y >= 94 && y < 118) {
				var steps:Array<Dynamic> = d.steps;
				choose("transparency", 10 * Std.int((x - 28) * steps.length / 264));
			} else if (y >= 128 && y < 156) {
				// Fold first: the mod takes garageAlwaysOpen as already folded or unfolded ("moe.open").
				slide(x < 160);
				choose("garageAlwaysOpen", x < 160);
			} else if (y >= 166 && y < 194)
				choose("theme", x < 160 ? "modern" : "classic");
			else if (y >= 204 && y < 232)
				choose("garageView", x < 160 ? "tiles" : "list");
			else if (y >= 248 && y < 276 && asked) {
				// Yes: the mod answers with its defaults via setData.
				if (x >= 200 && x < 244) {
					try {
						ExternalInterface.call("moe.set", "reset", true);
					} catch (_:flash.errors.Error) {}
				}
			} else if (y >= 248 && y < 276 && x >= 60 && x < 260)
				asking = true;
		} else if (page == VALUES && !d.garageAlwaysOpen)
			slide(!open);
		if (asked || asking)
			draw();
	}

	function choose(name:String, value:Dynamic) {
		if (untyped data[name] == value)
			return;
		untyped data[name] = value;
		// The share depends on full(): re-aim so the card keeps its pixel height.
		if (name == "garageView")
			aim(true);
		draw();
		try {
			ExternalInterface.call("moe.set", name, value);
		} catch (_:flash.errors.Error) {}
	}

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
		if (sliding && handle != null) {
			// Checked first, so the last frame draws the end state.
			sliding = flash.Lib.getTimer() - since < SLIDE;
			fold();
		}
		pulse();
	}

	/**
		Core AS3 only: Scaleform has no JSON class (Error #1065) and Haxe's reader fails there (Error #1014).
		shortcut: compact ASCII JSON with \u escapes as src/runtime.py writes it, other JSON needs a full reader.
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
				// Anything but "," ends the loop, so broken text cannot hang the client.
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
		under(282, 14, 22, 22, 11);
		button(shape(), 282, 14, 22, 22, page == OPTIONS);
		gear(293, 25, page == OPTIONS ? GOLD : INK);
		under(254, 14, 22, 22, 11);
		button(shape(), 254, 14, 22, 22, page == HELP);
		text("i", 15, page == HELP ? GOLD : INK, 265, 30.5, .5);
		text(d.title, 18, INK, 16, 31, 0, 0, 228);
		var marks:Int = d.marks;
		for (i in 0...3) {
			var on = i < marks;
			if (!on)
				under(16 + 25 * i, 47.5, 20, 6, 3);
			var g = shape(on ? [new GlowFilter(GOLD, .7, 10, 10, 1, 2)] : null);
			g.beginFill(on ? GOLD : WHITE, on ? 1 : .14);
			var e = classic ? 0 : 6;
			g.drawRoundRect(16 + 25 * i, 47.5, 20, 6, e, e);
			g.endFill();
		}
		label(d.marksLabel, 96, 54);

		if (page != VALUES) {
			if (page == OPTIONS)
				options(d);
			else
				help(d);
			return;
		}
		label(d.progress, 16, 83);
		var end = text(d.big, 28, GOLD, 16, 115, 0, -.56);
		text(d.unit, 15, MUTED, end + 2, 115);
		label(d.avgLabel, 304, 91, MUTED, 1);
		text(d.avg, 15, INK, 304, 115, 1);
		var fill:Float = d.fill;
		bar(16, 130, 288, fill, fill, null, GOLD, d.ticks, true);
		if (d.garageView == "list")
			list(d);
		else
			tiles(d);
	}

	function tiles(d:Dynamic) {
		var k = fading();
		under(16, 162, 288, 88, 12, k);
		box(16, 162, 288, 88, 12, WHITE, .045, .07);
		label(d.next, 28, 186);
		pill(d.pill, 292, 1, 172, 21, 9, 186, GOLD, GOLD, .16, 0, true);
		var stats:Array<Dynamic> = d.stats;
		var columns = [28, 128, 216];
		for (i in 0...3) {
			if (i > 0)
				box(columns[i] - 12, 201, 1, 38, 0, WHITE, .08);
			label(stats[i][0], columns[i], 213);
			text(stats[i][1], 15, i == 2 ? GOLD : INK, columns[i], 235);
		}
		label(d.thLabel, 16, 273);
		var th:Array<Dynamic> = d.th;
		for (i in 0...4) {
			var x = 16 + 73.5 * i;
			var done:Bool = th[i][2];
			under(x, 282, 67.5, 51, 9, k);
			box(x, 282, 67.5, 51, 9, done ? GREEN : WHITE, done ? .14 : .045, done ? .35 : .06, done ? GREEN : WHITE);
			if (done)
				check(x + 54.5, 294);
			label(th[i][0], x + 8, 301, done ? GREEN : MUTED);
			text(th[i][1], 13.5, done ? GREEN : INK, x + 8, 322);
		}
	}

	function list(d:Dynamic) {
		var stats:Array<Dynamic> = d.stats, th:Array<Dynamic> = d.th, names:Array<Dynamic> = d.names;
		var target:Int = d.target;
		label(d.thLabel, 24, 173);
		label(d.avgLabel, 242, 173, MUTED, 1);
		label(stats[2][0], 296, 173, MUTED, 1);
		var k = fading();
		for (i in 0...4) {
			var y = 180 + 29 * i;
			var done:Bool = th[i][2];
			var next = i == target;
			if (next) {
				under(16, y, 288, 26, 7, k);
				box(16, y, 288, 26, 7, GOLD, .1, .35, GOLD);
				var g = shape();
				g.beginFill(GOLD);
				g.moveTo(24, y + 9);
				g.lineTo(30, y + 13);
				g.lineTo(24, y + 17);
				g.endFill();
				pill(names[i], 94, 0, y + 4, 18, 7, y + 17, GOLD, GOLD, .16, 0, true);
				text(stats[2][1], 13, GOLD, 296, y + 17.5, 1);
			} else {
				if (done)
					check(30, y + 12);
				label(names[i], 94, y + 17, done ? GREEN : FAINT);
			}
			text(th[i][0], 13, next ? GOLD : done ? GREEN : INK, 44, y + 17.5);
			text(th[i][1], 13, done && !next ? GREEN : INK, 242, y + 17.5, 1);
		}
	}

	function options(d:Dynamic) {
		under(16, 72, 288, 218, 12, fading());
		box(16, 72, 288, 218, 12, WHITE, .045, .07);
		var steps:Array<Dynamic> = d.steps, always:Bool = d.garageAlwaysOpen;
		var chosen:Float = d.transparency;
		var step = Std.int(Math.min(Math.round(chosen / 10), steps.length - 1));
		label(d.clearLabel, 28, 94);
		label(steps[step], 292, 94, INK, 1);
		var pitch = 264 / steps.length;
		for (i in 0...steps.length) {
			if (i > step && late)
				under(28 + pitch * i, 102, pitch - 4, 10, 5);
			box(28 + pitch * i, 102, pitch - 4, 10, 5, i <= step ? GOLD : WHITE, i <= step ? 1 : .1);
		}
		var rows:Array<Array<Dynamic>> = [d.modes, d.themes, d.views];
		var list = d.garageView == "list";
		for (row in 0...3)
			for (i in 0...2) {
				var on = row == 0 ? (i == 0) == always : row == 1 ? (i == 1) == classic : (i == 1) == list;
				inner(28 + 135 * i, 128 + 38 * row, 129, 28, on);
				label(rows[row][i], 92.5 + 135 * i, 146 + 38 * row, on ? GOLD : INK, .5);
			}
		if (asking) {
			text(d.resetAsk, 11, GOLD, 28, 266, 0, LABEL, 166);
			inner(200, 248, 44, 28);
			inner(248, 248, 44, 28);
			label(d.yes, 222, 266, RED, .5);
			label(d.no, 270, 266, INK, .5);
		} else {
			inner(60, 248, 200, 28);
			label(d.reset, 160, 266, INK, .5);
		}
	}

	function help(d:Dynamic) {
		var info:Float = d.infoHigh;
		under(16, 72, 288, info - 88, 12, fading());
		box(16, 72, 288, info - 88, 12, WHITE, .045, .07);
		var blocks:Array<Dynamic> = d.help;
		var y = 99.0;
		for (block in blocks) {
			var lines:Array<Dynamic> = block;
			label(lines[0], 28, y, GOLD);
			for (i in 1...lines.length)
				text(lines[i], 12.5, INK, 28, y + 4 + 18 * i, 0, 0, 264);
			y += 18 * lines.length + 16;
		}
	}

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
		ring = new Shape();
		ring.graphics.beginFill(accent);
		ring.graphics.drawCircle(0, 0, 1);
		ring.graphics.endFill();
		ring.x = 17.5;
		ring.y = 19.5;
		content.addChild(ring);
		pulse();
		var g = shape();
		g.beginFill(accent);
		g.drawCircle(17.5, 19.5, 3.5);
		g.endFill();
		var end = label(d.live, 29, 23);
		text(d.name, 13, MUTED, 222, 24, 1, 0, 222 - end - 12);

		var x = 14.0;
		if (d.tilde)
			x = text("~", 19, MUTED, x, 58.5) + 1;
		x = text(d.big, 26, INK, x, 58.5, 0, -.52);
		text(d.unit, 15, MUTED, x + 2, 58.5);
		if (d.change != null) {
			var arrow:Int = d.arrow;
			var tf = field(d.change, 13, accent);
			var left = 222 - (9 + (arrow != 0 ? 13 : 0) + tf.textWidth + 9);
			under(left, 38.5, 222 - left, 24, 12, fading());
			box(left, 38.5, 222 - left, 24, 12, accent, .16, .38, accent);
			if (arrow != 0) {
				var g = shape();
				g.beginFill(accent);
				var tip = arrow > 0 ? 47 : 54, base = arrow > 0 ? 54 : 47;
				g.moveTo(left + 13, tip);
				g.lineTo(left + 17, base);
				g.lineTo(left + 9, base);
				g.endFill();
			}
			place(tf, left + 9 + (arrow != 0 ? 13 : 0), 55);
		}

		var b:Array<Dynamic> = d.bar;
		var hint:String = d.hint;
		bar(14, 78, 208, b == null ? 0 : b[0], b == null ? 0 : b[1], d.forecast, accent, d.ticks, hint == "");
		label(hint, 14, 102.5, FAINT);
		box(14, 108, 208, 1, 0, mix(GROUND, WHITE, .08), 1);
		end = label(d.dmgLabel, 14, 130);
		text(d.dmg, 14, INK, end + 7, 130);
		var tf = field(d.assist, 14, INK);
		place(tf, 222, 130, 1);
		label(d.assistLabel, 222 - tf.textWidth - 7, 130, MUTED, 1);
	}

	function bar(x:Float, y:Float, w:Float, low:Float, high:Float, forecast:Null<Float>, colour:Int, ticks:Array<Dynamic>, labels:Bool) {
		under(x, y, w, 8, 4);
		box(x, y, w, 8, 4, WHITE, .1);
		if (low > 0) {
			var g = shape([new GlowFilter(GOLD, .55, 12, 12, 1, 2)]);
			var m = new Matrix();
			m.createGradientBox(w * low, 8, 0, x, y);
			g.beginGradientFill(GradientType.LINEAR, [0xd18e35, GOLD], [1, 1], [0, 255], m);
			capsule(g, x, y, w * low, 8, true, high <= low);
			g.endFill();
		}
		if (high > low) {
			var width = Math.max(w * (high - low), 3);
			var g = shape([new GlowFilter(colour, .65, 12, 12, 1, 2)]);
			g.beginFill(colour);
			capsule(g, Math.min(x + w * low, x + w - width), y, width, 8, low <= 0, true);
			g.endFill();
		}
		if (forecast != null) {
			var g = shape();
			g.beginFill(colour);
			g.moveTo(x + w * forecast - 4, y - 9);
			g.lineTo(x + w * forecast + 4, y - 9);
			g.lineTo(x + w * forecast, y - 4);
			g.endFill();
		}
		for (tick in ticks) {
			var tx = x + w * tick[0] / 100;
			var hit:Bool = tick[2];
			if (!hit)
				under(tx - 1, y - 4, 2, 16, 1);
			box(tx - 1, y - 4, 2, 16, 1, hit ? 0x0b121a : WHITE, hit ? .75 : .55);
			if (labels)
				text(tick[1], 10, FAINT, tx, y + 24.5, .5, .6);
		}
	}

	/** Knockout drops the shape's own fill, so no black shows through a translucent ground. **/
	function shade(distance:Float, alpha:Float, blur:Float):Shape {
		var s = new Shape();
		s.filters = [new DropShadowFilter(distance, 90, 0, alpha, blur, blur, 1, 2, false, true)];
		content.addChild(s);
		return s;
	}

	function surface(height:Float) {
		var e = classic ? 0 : 32;
		for (s in shades) {
			s.graphics.clear();
			s.graphics.beginFill(0);
			s.graphics.drawRoundRect(0, 0, wide, height, e, e);
			s.graphics.endFill();
		}
		ground.graphics.clear();
		groundFill(ground.graphics, 1, 1, wide - 2, height - 2, classic ? 0 : 30);
		var g = rim.graphics;
		g.clear();
		if (classic) {
			g.beginFill(0x4d4b41);
			outline(g, 0, 0, wide, height, 0, true);
			outline(g, 1, 1, wide - 2, height - 2, 0, false);
			g.endFill();
			g.beginFill(accent);
			g.drawRect(1, 1, wide - 2, 2);
			g.endFill();
			return;
		}
		var m = new Matrix();
		m.createGradientBox(wide, height, Math.PI / 3, 0, 0);
		g.beginGradientFill(GradientType.LINEAR, [accent, WHITE, WHITE, WHITE], [.75, .07, .04, .14], [0, 97, 179, 255], m);
		outline(g, 0, 0, wide, height, 16, true);
		outline(g, 1, 1, wide - 2, height - 2, 15, false);
		g.endFill();
	}

	/**
		Opposite outlines in one fill leave a ring under any fill rule.
		Two drawRoundRect in one fill showed a triangle in the game.
	**/
	function outline(g:Graphics, x:Float, y:Float, w:Float, h:Float, r:Float, clockwise:Bool) {
		var path:Array<Array<Float>> = [[x + r, y]];
		var corners = [[x + w - r, y + r], [x + w - r, y + h - r], [x + r, y + h - r], [x + r, y + r]];
		for (i in 0...4) {
			var cx = corners[i][0], cy = corners[i][1], a = Math.PI / 2 * (i - 1);
			path.push([cx + r * Math.cos(a), cy + r * Math.sin(a)]);
			for (k in 0...2) {
				var end = a + Math.PI / 4 * (k + 1), mid = a + Math.PI / 8 * (2 * k + 1), far = r / Math.cos(Math.PI / 8);
				path.push([cx + r * Math.cos(end), cy + r * Math.sin(end), cx + far * Math.cos(mid), cy + far * Math.sin(mid)]);
			}
		}
		if (clockwise) {
			g.moveTo(path[0][0], path[0][1]);
			for (i in 1...path.length) {
				var p = path[i];
				if (p.length > 2)
					g.curveTo(p[2], p[3], p[0], p[1]);
				else
					g.lineTo(p[0], p[1]);
			}
			return;
		}
		var i = path.length - 1;
		g.moveTo(path[i][0], path[i][1]);
		while (i > 0) {
			var p = path[i], q = path[i - 1];
			if (p.length > 2)
				g.curveTo(p[2], p[3], q[0], q[1]);
			else
				g.lineTo(q[0], q[1]);
			i--;
		}
	}

	/** The gradient spans the open card, not the box: grounds under parts match the card at any height. **/
	function groundFill(g:Graphics, x:Float, y:Float, w:Float, h:Float, e:Float) {
		var m = new Matrix();
		m.createGradientBox(wide - 2, span - 2, Math.PI / 2, 1, 1);
		g.beginGradientFill(GradientType.LINEAR, [TOP, BOTTOM], [1, 1], [0, 255], m);
		g.drawRoundRect(x, y, w, h, e, e);
		g.endFill();
		if (classic)
			return;
		var rx = .9 * (wide - 2), ry = .6 * (span - 2), cx = glowRight ? wide - 1 : 1;
		m = new Matrix();
		m.createGradientBox(2 * rx, 2 * ry, 0, cx - rx, 1 - ry);
		g.beginGradientFill(GradientType.RADIAL, [accent, accent], [.24, 0], [0, 178], m);
		g.drawRoundRect(x, y, w, h, e, e);
		g.endFill();
	}

	/** Ground under a translucent part, so it looks as on the opaque card while the card's ground fades. **/
	function under(x:Float, y:Float, w:Float, h:Float, radius:Float, k:Float = 1) {
		var s = new Shape();
		s.alpha = k;
		groundFill(s.graphics, x, y, w, h, classic ? 0 : 2 * radius);
		layer.addChild(s);
	}

	function fading():Float {
		// The faded ground already lies beneath: k tops it up to 1.1 - through / 2.
		return late ? (through + .2) / (2 * through) : 1;
	}

	function inner(x:Float, y:Float, w:Float, h:Float, on:Bool = false) {
		if (late)
			under(x, y, w, h, h / 2);
		button(shape(), x, y, w, h, on);
	}

	static function mix(a:Int, b:Int, share:Float):Int {
		var c = 0;
		for (shift in [16, 8, 0]) {
			var x = (a >> shift) & 0xff, y = (b >> shift) & 0xff;
			c |= Std.int(x + (y - x) * share + .5) << shift;
		}
		return c;
	}

	function shape(?filters:Array<BitmapFilter>):Graphics {
		var s = new Shape();
		if (filters != null)
			s.filters = filters;
		layer.addChild(s);
		return s.graphics;
	}

	function box(x:Float, y:Float, w:Float, h:Float, radius:Float, colour:Int, alpha:Float, lineAlpha:Float = 0, line:Int = WHITE) {
		var g = shape();
		var e = classic ? 0 : 2 * radius;
		g.beginFill(colour, alpha);
		g.drawRoundRect(x, y, w, h, e, e);
		g.endFill();
		if (lineAlpha > 0) {
			g.lineStyle(1, line, lineAlpha);
			g.drawRoundRect(x + .5, y + .5, w - 1, h - 1, Math.max(e - 1, 0), Math.max(e - 1, 0));
		}
	}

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

	function check(x:Float, y:Float) {
		var g = shape();
		g.lineStyle(2, GREEN, 1, false, LineScaleMode.NORMAL, CapsStyle.SQUARE, JointStyle.MITER);
		g.moveTo(x - 2.83, y + 1.41);
		g.lineTo(x - 1.41, y + 2.83);
		g.lineTo(x + 2.83, y - 1.41);
	}

	function pill(value:String, x:Float, align:Float, y:Float, height:Float, pad:Float, baseline:Float, colour:Int, fill:Int, alpha:Float, lineAlpha:Float, nested = false):Float {
		var tf = field(value, 11, colour, LABEL);
		var left = x - align * (pad + tf.textWidth + pad);
		if (!nested || late)
			under(left, y, pad + tf.textWidth + pad, height, height / 2);
		box(left, y, pad + tf.textWidth + pad, height, height / 2, fill, alpha, lineAlpha);
		place(tf, left + pad, baseline);
		return left;
	}

	/** $FieldFont and $TitleFont come from gfxfontlib.swf, imported by swf.py; without glyphs Inter stays. **/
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

	function place(tf:TextField, x:Float, y:Float, align:Float = 0):Float {
		var width = tf.textWidth;
		// A text field keeps a gutter of 2 px around its text.
		tf.x = x - align * width - 2;
		tf.y = y - 2 - tf.getLineMetrics(0).ascent;
		layer.addChild(tf);
		return x - align * width + width;
	}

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
