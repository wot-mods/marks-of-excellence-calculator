import haxe.macro.Context;
import haxe.macro.Expr;

/**
	Declares flash.Boot.card (swf.py adds this macro): the mod reads movie.root.card, and Haxe classes are sealed.
	Drops Boot.fromCodePoint (characters above U+FFFF only): its flash.utils.Endian fails in Scaleform (Error #1014).
**/
class Root {
	public static function build():Array<Field> {
		var fields = [for (f in Context.getBuildFields()) if (f.name != "fromCodePoint") f];
		var pos = Context.currentPos();
		fields.push({
			name: "card",
			access: [APublic],
			kind: FVar(macro :flash.display.Sprite),
			meta: [{name: ":keep", pos: pos}],
			pos: pos
		});
		return fields;
	}
}
