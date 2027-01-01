package com.chroniclecaravans.world;

import java.util.ArrayList;
import java.util.List;
import java.util.function.Consumer;

import com.chroniclecaravans.CCConfig;
import com.chroniclecaravans.Region;
import com.chroniclecaravans.Trading;
import net.minecraft.ChatFormatting;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.RandomSource;
import net.minecraft.world.Container;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;

/**
 * The mayor's orders: every morning a town asks for a few goods (mostly what foreign caravans sell, and what
 * caravans look for), and pays whoever brings them, a little better than the caravans would. One order per town
 * level, three at most; unfilled orders are withdrawn the next morning.
 */
public final class Orders {
    private Orders() {}

    public static final int MAX = 3;
    /** Prosperity an order brings to the town once filled. */
    public static final int PROSPERITY = 5;

    /** One order on the mayor's board. */
    public static final class Order {
        public final Item item;
        public final int count, reward;
        public int got;
        public String by = "";

        Order(Item item, int count, int reward) {
            this.item = item;
            this.count = count;
            this.reward = reward;
        }

        public boolean done() {
            return got >= count;
        }

        CompoundTag save() {
            CompoundTag t = new CompoundTag();
            t.putString("Item", key(item));
            t.putInt("Count", count);
            t.putInt("Reward", reward);
            t.putInt("Got", got);
            t.putString("By", by);
            return t;
        }

        static Order load(CompoundTag t) {
            String k = com.chroniclecaravans.platform.Nbt.getString(t, "Item");
            for (Candidate c : pool()) {
                if (key(c.item).equals(k)) {
                    Order o = new Order(c.item, com.chroniclecaravans.platform.Nbt.getInt(t, "Count"), com.chroniclecaravans.platform.Nbt.getInt(t, "Reward"));
                    o.got = com.chroniclecaravans.platform.Nbt.getInt(t, "Got");
                    o.by = com.chroniclecaravans.platform.Nbt.getString(t, "By");
                    return o;
                }
            }
            return null;
        }
    }

    static String key(Item item) {
        return BuiltInRegistries.ITEM.getKey(item).toString();
    }

    /** Something a town may ask for: so many of an item, worth so many emeralds at the caravans. */
    record Candidate(Item item, int count, int emeralds, Region from) {}

    private static List<Candidate> pool;

    /** Everything a town may order: what caravans look for, and the cheaper goods they sell. */
    static synchronized List<Candidate> pool() {
        if (pool == null) {
            List<Candidate> out = new ArrayList<>();
            for (Region r : Region.values()) {
                for (Region.Good g : r.wants()) add(out, new Candidate(g.costItem(), g.costCount(), g.count(), null));
                for (Region.Good g : r.goods()) {
                    if (g.kind() != Region.KIND_BUY || g.level() > 2 || g.costItem() != Items.EMERALD || g.count() < 2) continue;
                    add(out, new Candidate(g.item(), g.count(), g.costCount(), r));
                }
            }
            pool = out;
        }
        return pool;
    }

    private static void add(List<Candidate> out, Candidate c) {
        for (Candidate o : out) if (o.item == c.item) return;
        out.add(c);
    }

    /** The day (morning to morning) a time falls on. */
    public static long day(ServerLevel level) {
        return Math.floorDiv(com.chroniclecaravans.platform.Compat.dayTime(level), 24000L);
    }

    /** Minutes of game time until the next morning (new orders). */
    public static int minutesLeft(ServerLevel level) {
        long t = Math.floorMod(com.chroniclecaravans.platform.Compat.dayTime(level), 24000L);
        return (int) Math.max(1, Math.round((24000 - t) / 1200.0));
    }

    /**
     * New orders for a new day (the same for every player: they come from the town and the date). A town that grows
     * during the day posts the orders of its new level at once.
     */
    public static void refresh(ServerLevel level, Town t) {
        long day = day(level);
        if (t.ordersDay != day) {
            t.ordersDay = day;
            t.orders.clear();
            CaravanData.get(level).setDirty();
        }
        if (!CCConfig.TOWN_ORDERS.get() || t.level <= 0) return;
        int n = Math.min(MAX, t.level);
        if (t.orders.size() >= n) return;
        Region home = Region.at(level, t.pos);
        RandomSource rnd = RandomSource.create(t.pos.asLong() * 6151L + day * 92821L + t.orders.size() * 7919L);
        List<Candidate> options = new ArrayList<>();
        for (Candidate c : pool()) {
            boolean taken = false;
            for (Order o : t.orders) if (o.item == c.item) taken = true;
            if (c.from != home && !taken) options.add(c);
        }
        while (t.orders.size() < n && !options.isEmpty()) {
            Candidate c = options.remove(rnd.nextInt(options.size()));
            int stacks = 1 + (t.level >= 3 && rnd.nextBoolean() ? 1 : 0);
            int count = Math.min(64 * 2, c.count * stacks);
            // A little better than the caravans pay (or charge): the town wants it here, now
            int reward = (int) Math.ceil(c.emeralds * stacks * 1.35) + t.level;
            t.orders.add(new Order(c.item, count, Math.max(2, Math.min(32, reward))));
        }
        CaravanData.get(level).setDirty();
    }

    /**
     * Someone brings goods for order {@code k}: takes what is still missing from {@code from} (the hotbar and the
     * main inventory). Once the order is filled, {@code pay} receives the emeralds and the town prospers.
     * Returns how many items were taken.
     */
    public static int fill(ServerLevel level, Town t, int k, Container from, Consumer<ItemStack> pay, ServerPlayer who) {
        if (k < 0 || k >= t.orders.size()) return 0;
        Order o = t.orders.get(k);
        if (o.done()) return 0;
        int n = Math.min(o.count - o.got, Trading.count(from, o.item));
        if (n <= 0) return 0;
        Trading.take(from, o.item, n);
        o.got += n;
        if (o.done()) {
            o.by = who == null ? "?" : who.getName().getString();
            int left = o.reward;
            while (left > 0) {
                ItemStack e = new ItemStack(Items.EMERALD, Math.min(64, left));
                left -= e.getCount();
                pay.accept(e);
            }
            Towns.prosper(level, t.pos, PROSPERITY);
            if (who != null) {
                CaravanData.get(level).addXp(who, 2, "reason.chroniclecaravans.order");
                CaravanData.Stop stop = CaravanData.get(level).stop(t.pos);
                Component msg = Component.translatable("msg.chroniclecaravans.order_filled", new ItemStack(o.item).getHoverName(), o.reward,
                        stop == null ? Component.literal("?") : stop.displayName()).withStyle(ChatFormatting.GREEN);
                who.sendSystemMessage(msg);
            }
        }
        CaravanData.get(level).setDirty();
        return n;
    }

    static void save(Town t, CompoundTag tag) {
        tag.putLong("OrdersDay", t.ordersDay);
        net.minecraft.nbt.ListTag list = new net.minecraft.nbt.ListTag();
        for (Order o : t.orders) list.add(o.save());
        tag.put("Orders", list);
    }

    static void load(Town t, CompoundTag tag) {
        t.ordersDay = tag.contains("OrdersDay") ? com.chroniclecaravans.platform.Nbt.getLong(tag, "OrdersDay") : -1;
        net.minecraft.nbt.ListTag list = com.chroniclecaravans.platform.Nbt.getList(tag, "Orders");
        for (int i = 0; i < list.size(); i++) {
            Order o = Order.load(com.chroniclecaravans.platform.Nbt.at(list, i));
            if (o != null) t.orders.add(o);
        }
    }
}
