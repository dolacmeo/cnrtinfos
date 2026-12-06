/*!
 * CNRTINFOS 页面脚本 20261206
 * 源文件：web/cnrtinfos.js；由 scripts/build_web.py 复制到 dist/cnrtinfos.js。
 *
 * 自动完成：
 *   - 为 [data-cnrt-logo] 挂上台标（雪碧图 / 单图 / 占位图）
 *   - 为 [data-cnrt-channel] 与 .cnrt-ch-<台号> 懒加载频道元信息（名称、别名、频率）
 *   - 为 [data-cnrt-icon] / [data-cnrt-site] / [data-cnrt-vendor] / [data-cnrt-carrier] 添加类名
 *   - 若页面未引入样式表，自动插入同目录下的 cnrtinfos.css
 *
 * 不依赖任何第三方库；连续点击 / 多次 mount 不会重复请求。
 */
(function (global) {
  "use strict";

  var VERSION = "20261206";
  var script = document.currentScript;
  var baseUrl = script && script.src ? new URL(".", script.src).href : "";

  var config = {
    baseUrl: baseUrl,
    files: { tv: "tv.json", radio: "radio.json" },
    lazy: true,          // 用 IntersectionObserver 延迟加载频道元信息
    autoMount: true,     // DOM 就绪后自动扫描
    autoStyle: true,     // 未引入 cnrtinfos.css 时自动插入
    metadata: true       // 是否回填 title / aria-label
  };

  var cache = Object.create(null);
  var seen = typeof WeakSet === "function" ? new WeakSet() : null;
  var readyQueue = [];
  var ready = false;
  var observer = null;

  function absolute(path) {
    if (!config.baseUrl) return path;
    try { return new URL(path, config.baseUrl).href; } catch (e) { return path; }
  }

  function mediaOf(number) {
    var s = String(number || "");
    return s.length === 10 && s.charAt(6) === "1" ? "radio" : "tv";
  }

  function padNumber(ref) {
    var s = String(ref == null ? "" : ref).trim();
    return /^\d{1,10}$/.test(s) ? ("0000000000" + s).slice(-10) : s;
  }

  function load(media) {
    if (!cache[media]) {
      var url = absolute(config.files[media] || (media + ".json"));
      cache[media] = fetch(url, { credentials: "same-origin" })
        .then(function (res) {
          if (!res.ok) throw new Error("CNRTINFOS: 无法加载 " + url + "（HTTP " + res.status + "）");
          return res.json();
        })
        .then(function (doc) {
          var byNumber = Object.create(null);
          var byId = Object.create(null);
          (doc.channels || []).forEach(function (ch) {
            if (ch && ch.number) byNumber[ch.number] = ch;
            if (ch && ch.id) byId[ch.id] = ch;
          });
          return { doc: doc, byNumber: byNumber, byId: byId };
        });
    }
    return cache[media];
  }

  function lookup(index, key) {
    return index.byNumber[key] || index.byId[key] || null;
  }

  function channel(ref) {
    var key = String(ref == null ? "" : ref).trim();
    if (/^\d{10}$/.test(key)) {
      return load(mediaOf(key)).then(function (index) { return lookup(index, key); });
    }
    return load("tv").then(function (index) {
      var hit = lookup(index, key);
      if (hit) return hit;
      return load("radio").then(function (radioIndex) { return lookup(radioIndex, key); });
    });
  }

  function setMedia(el, number) {
    el.setAttribute("data-cnrt-media", mediaOf(number));
    el.setAttribute("data-cnrt-number", number);
  }

  function applyLogo(el, number, options) {
    options = options || {};
    el.classList.add("cnrt-logo");
    el.classList.add("cnrt-ch-" + number);
    setMedia(el, number);

    var mode = options.mode || el.getAttribute("data-cnrt-mode");
    var size = options.size || el.getAttribute("data-cnrt-size");
    if (mode) el.classList.add("cnrt-logo--" + mode);
    if (size) el.classList.add("cnrt-logo--" + size);
    return el;
  }

  function decorate(el, number) {
    channel(number).then(function (ch) {
      if (!ch) return;
      el.setAttribute("data-cnrt-ready", "1");
      if (config.metadata) {
        if (!el.hasAttribute("aria-label")) el.setAttribute("aria-label", ch.name);
        if (!el.hasAttribute("title")) el.setAttribute("title", ch.name);
      }
      var field = el.getAttribute("data-cnrt-label");
      if (field && !el.textContent.trim()) {
        el.textContent = field === "number" ? ch.number
          : field === "id" ? ch.id
          : field === "category" ? ch.category
          : field === "level" ? ch.level
          : ch.name;
      }
      if (typeof CustomEvent === "function") {
        el.dispatchEvent(new CustomEvent("cnrt:channel", { bubbles: true, detail: ch }));
      }
    }).catch(function (err) {
      if (global.console && console.warn) console.warn(err);
      el.setAttribute("data-cnrt-error", "1");
    });
  }

  function watch(el, ref) {
    if (!config.metadata) return;
    if (!config.lazy || !("IntersectionObserver" in global)) {
      decorate(el, ref);
      return;
    }
    if (!observer) {
      observer = new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
          if (!entry.isIntersecting) return;
          observer.unobserve(entry.target);
          decorate(entry.target, entry.target.getAttribute("data-cnrt-number") || entry.target.getAttribute("data-cnrt-channel"));
        });
      }, { rootMargin: "200px 0px" });
    }
    observer.observe(el);
  }

  function mark(el) {
    if (seen) {
      if (seen.has(el)) return false;
      seen.add(el);
    } else if (el.getAttribute("data-cnrt-done") === "1") {
      return false;
    }
    el.setAttribute("data-cnrt-done", "1");
    return true;
  }

  function mountElement(el) {
    if (!mark(el)) return;

    var logoRef = el.getAttribute("data-cnrt-logo");
    if (logoRef) {
      var number = padNumber(logoRef);
      applyLogo(el, number);
      watch(el, number);
    }

    var channelRef = el.getAttribute("data-cnrt-channel");
    if (channelRef) {
      var ref = /^\d{1,10}$/.test(channelRef.trim()) ? padNumber(channelRef) : channelRef.trim();
      el.setAttribute("data-cnrt-number", ref);
      watch(el, ref);
    }

    var icon = el.getAttribute("data-cnrt-icon");
    if (icon) el.classList.add("cnrt-icon", "cnrt-i-" + icon);

    var site = el.getAttribute("data-cnrt-site");
    if (site) el.classList.add("cnrt-site", "cnrt-site-" + site);

    var vendor = el.getAttribute("data-cnrt-vendor");
    if (vendor) el.classList.add("cnrt-vendor", "cnrt-vendor-" + vendor);

    var carrier = el.getAttribute("data-cnrt-carrier");
    if (carrier) el.classList.add("cnrt-carrier", "cnrt-carrier-" + carrier);
  }

  function scan(root) {
    root = root || document;
    var selector = "[data-cnrt-logo],[data-cnrt-channel],[data-cnrt-icon],[data-cnrt-site],[data-cnrt-vendor],[data-cnrt-carrier]";
    var nodes = root.querySelectorAll ? root.querySelectorAll(selector) : [];
    Array.prototype.forEach.call(nodes, mountElement);

    // 仅写了 .cnrt-ch-<台号> 的静态节点：补数据属性并懒加载元信息
    var statics = root.querySelectorAll ? root.querySelectorAll(".cnrt-ch-[class]") : [];
    Array.prototype.forEach.call(statics, function (el) {
      var match = /cnrt-ch-(\d{10})/.exec(el.className);
      if (!match) return;
      if (!el.hasAttribute("data-cnrt-logo") && !el.hasAttribute("data-cnrt-number")) {
        setMedia(el, match[1]);
        watch(el, match[1]);
      }
    });

    if (root.nodeType === 1) mountElement(root);
  }

  function ensureStyle() {
    if (!config.autoStyle || !document.head) return;
    if (document.querySelector('link[data-cnrt-styles],link[href$="cnrtinfos.css"]')) return;
    var link = document.createElement("link");
    link.rel = "stylesheet";
    link.href = absolute("cnrtinfos.css");
    link.setAttribute("data-cnrt-styles", "");
    document.head.appendChild(link);
  }

  function finish() {
    ensureStyle();
    if (config.autoMount) scan(document);
    ready = true;
    while (readyQueue.length) {
      try { readyQueue.shift()(api); } catch (err) { if (global.console) console.error(err); }
    }
  }

  function create(tag, className) {
    var el = document.createElement(tag);
    el.className = className;
    return el;
  }

  var api = {
    version: VERSION,
    config: config,

    /** 挂载指定容器（默认 document），可重复调用 */
    mount: function (root) { scan(root); return api; },

    /** 取频道记录（台号或 id），返回 Promise */
    channel: channel,

    /** 生成一个台标元素 */
    logo: function (number, options) {
      options = options || {};
      var el = create(options.tag || "span", "cnrt-logo");
      applyLogo(el, padNumber(number), options);
      if (options.title) el.setAttribute("title", options.title);
      return el;
    },

    /** 生成一个图标元素 */
    icon: function (name, options) {
      options = options || {};
      var el = create(options.tag || "i", "cnrt-icon cnrt-i-" + name);
      if (options.size) el.classList.add("cnrt-icon--" + options.size);
      return el;
    },

    /** 配置覆盖；修改 baseUrl 会清空已加载缓存 */
    configure: function (patch) {
      patch = patch || {};
      if (patch.baseUrl && patch.baseUrl !== config.baseUrl) {
        config.baseUrl = patch.baseUrl;
        cache = Object.create(null);
      }
      if (patch.files) config.files = Object.assign({}, config.files, patch.files);
      ["lazy", "autoMount", "autoStyle", "metadata"].forEach(function (key) {
        if (key in patch) config[key] = !!patch[key];
      });
      return api;
    },

    /** 就绪回调 */
    ready: function (fn) {
      if (typeof fn !== "function") return api;
      if (ready) fn(api); else readyQueue.push(fn);
      return api;
    }
  };

  global.CNRTINFOS = api;

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", finish);
  } else {
    finish();
  }
})(window);
