import haxe.macro.Context;
import haxe.macro.Expr;

/**
	Build macro for flash.Boot, the document class of every Haxe film. The mod reaches the card as
	movie.root.card, like the client reaches its own films' parts (movie.root.dmgIndicator).
	Haxe's classes are sealed, so the field must be declared; swf.py adds this macro to flash.Boot.
	It also drops Boot.fromCodePoint (characters above U+FFFF, unused here): it needs
	flash.utils.Endian, which no film of the client uses (AGENTS.md, Error #1014).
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
