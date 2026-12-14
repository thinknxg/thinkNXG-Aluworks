// thinkNXG Aluworks: keeps people inside the Aluworks app when they open thinkNXG ERP documents, and shows thinkNXG names.
// Nothing here changes thinkNXG ERP or the framework; it wraps two desk functions and rewrites chrome text.
(function () {
	const APP = "thinknxg_aluworks";
	const NAMES = [
		["Frappe Framework", "thinkNXG Framework"], ["Frappe Cloud", "thinkNXG Cloud"], ["Frappe HR", "thinkNXG HR"],
		["ERPNext", "thinkNXG ERP"], ["Frappe", "thinkNXG"],
	];
	const LINKS = [
		["frappe.io/erpnext", "thinknxg.com"], ["frappe.io/support", "thinknxg.com/thinkdesk"], ["discuss.frappe.io", "discuss.thinknxg.com"],
		["docs.frappe.io/erpnext", "docs.thinknxg.com/thinknxgerp"], ["docs.frappe.io/framework", "docs.thinknxg.com/thinknxgframework"], ["frappe.io", "thinknxg.com"],
	];
	// where product names are chrome, never a document's data
	const CHROME = ".navbar, .dropdown-menu, .modal, .msgprint, .desk-alert, .apps-screen, .desktop-container, .dock, .sidebar-panel, .sidebar-header, .app-switcher";
	const SKIP = "input, textarea, select, [contenteditable], .ql-editor, .form-layout, .list-row, .grid-body, .page-head, .page-title";

	function rename(text) {
		NAMES.forEach(([from, to]) => { text = text.split(from).join(to); });
		return text;
	}

	function rewrite(root) {
		const scope = root.nodeType === 1 ? [root, ...root.querySelectorAll("*")] : [];
		scope.forEach((el) => {
			if (el.tagName === "A" && el.href && /frappe\.io/.test(el.href)) {
				let href = el.getAttribute("href");
				LINKS.forEach(([from, to]) => { href = href.replace(from, to); });
				el.setAttribute("href", href);
			}
			if (el.tagName === "IMG" && /frappe-comp-logo|frappe-framework-logo|erpnext-logo/.test(el.getAttribute("src") || "")) {
				el.setAttribute("src", "/assets/" + APP + "/images/thinknxg-aluworks-logo.svg");
			}
		});
		const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
		const nodes = [];
		while (walker.nextNode()) nodes.push(walker.currentNode);
		nodes.forEach((node) => {
			if (!/Frappe|ERPNext/.test(node.nodeValue)) return;
			const parent = node.parentElement;
			if (!parent || parent.closest(SKIP)) return;
			node.nodeValue = rename(node.nodeValue);
		});
	}

	function brand() {
		if (!document.body) return;
		document.querySelectorAll(CHROME).forEach(rewrite);
		if (/Frappe|ERPNext/.test(document.title)) document.title = rename(document.title);
	}

	// the apps screen, dock and sidebar header read the app titles from the boot data
	function rename_apps() {
		((frappe.boot && frappe.boot.app_data) || []).forEach((app) => {
			if (app.app_title) app.app_title = rename(app.app_title);
		});
	}

	function ours(shell) {
		const sidebar = ((frappe.boot && frappe.boot.module_sidebars) || {})[shell];
		return !!sidebar && sidebar.app === APP;
	}

	// Opening a thinkNXG ERP document from an Aluworks screen keeps the Aluworks sidebar. Documents an Aluworks module owns open there
	// even from a bare link; for any other document the sidebar on screen is kept while it is an Aluworks one. Choosing another app
	// from the dock or apps screen still switches, because that goes through open_module, not through a route.
	function keep_context() {
		const sidebar = frappe.app && frappe.app.sidebar;
		if (!sidebar || sidebar.__nxg_context) return !!sidebar;
		sidebar.__nxg_context = true;
		const owned = (frappe.boot && frappe.boot.nxg_owned) || {};
		frappe.boot.canonical_shell = frappe.boot.canonical_shell || {};
		const docs = (frappe.boot.canonical_shell.DocType = frappe.boot.canonical_shell.DocType || {});
		Object.keys(owned).forEach((doctype) => { if (ours(owned[doctype])) docs[doctype] = owned[doctype]; });
		const original = sidebar.shell_for_route.bind(sidebar);
		sidebar.shell_for_route = function (route) {
			const target = original(route);
			const current = this.current_module;
			if (!target || !current || target === current || ours(target) || !ours(current)) return target;
			if (route[0] === "Workspaces" || route[0] === "private") return target;
			return this.entity_from_route(route) ? current : target;
		};
		return true;
	}

	rename_apps();
	let tries = 0;
	const timer = setInterval(() => {
		tries += 1;
		if (keep_context() || tries > 100) clearInterval(timer);
	}, 200);
	window.addEventListener("DOMContentLoaded", () => {
		brand();
		new MutationObserver(() => { clearTimeout(brand.t); brand.t = setTimeout(brand, 150); }).observe(document.body, { childList: true, subtree: true });
	});
})();
