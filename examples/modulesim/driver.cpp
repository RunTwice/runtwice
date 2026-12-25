#include <reservation.hpp>

#include <iostream>
#include <optional>
#include <set>
#include <stdexcept>
#include <string>

void require(bool condition) {
    if (!condition) throw std::runtime_error("invalid operation or timer state");
}

class ManualTimers {
public:
    int now = 0;

    void record(const std::string& name, int value) const {
        std::cout << now << ' ' << name << ' ' << value << '\n';
    }

    void arm(int deadline) {
        require(deadline > now && pending.insert(deadline).second);
        record("armed", deadline);
    }

    void advance(int time) {
        require(time > now && (pending.empty() || time <= *pending.begin()));
        now = time;
        record("advanced", now);
    }

    void deliver(int deadline, Reservation& reservation, bool drop) {
        require(now == deadline && pending.erase(deadline) == 1);
        if (drop) {
            record("dropped", deadline);
            return;
        }
        reservation.on_timeout(deadline);
        record("fired", deadline);
    }

private:
    std::set<int> pending;
};

int main() try {
    ManualTimers timers;
    std::optional<Reservation> reservation;
    std::string op;
    while (std::cin >> op) {
        if (op == "sample") {
            require(reservation.has_value());
            timers.record("active", reservation->active());
            continue;
        }
        int value;
        require(bool(std::cin >> value));
        if (op == "reserve") {
            require(!reservation);
            reservation.emplace(value, [&](int deadline) { timers.arm(deadline); });
            timers.record("reserved", value);
        } else if (op == "advance") {
            timers.advance(value);
        } else if (op == "renew" && reservation) {
            bool accepted = reservation->renew(value);
            timers.record(accepted ? "renewed" : "rejected", value);
        } else if ((op == "fire" || op == "drop") && reservation) {
            timers.deliver(value, *reservation, op == "drop");
        } else {
            throw std::runtime_error("unsupported operation");
        }
    }
    require(std::cin.eof());
} catch (const std::exception& error) {
    std::cerr << error.what() << '\n';
    return 1;
}
