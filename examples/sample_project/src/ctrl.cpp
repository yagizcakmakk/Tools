#include <vector>
namespace app {
class Controller : public Base {
public:
    Controller(int gain) : m_gain(gain), m_err{0} {}
    /// Updates the error
    void update(const std::vector<int>& samples) {
        for (const auto& s : samples) {
            m_err += s - m_ref;
        }
        try {
            apply(m_err * m_gain);
        } catch (const std::exception& e) {
            m_err = 0;
            throw;
        }
    }
private:
    int m_gain;
    int m_err;
};
}
int Controller2::calc(int a, int b) const
{
    return a > b ? a : b;
}
